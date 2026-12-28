"""El calendari del club (ENC-170, decisió 134): els festius i els dies que el club tanca.

Són dades (`ClubDay`): neix buit i s'edita a «Ajustos › Calendari del club», amb «Cons.» o «Sí» a
`settings.section.calendar` (RN-RP-22). Un dia marcat avisa i prou: no prohibeix res, no mou cap
sessió i cap termini no passa a dies hàbils.

Per a la resta de mòduls, `on(day)` diu si un dia és festiu o tancat i per què (`reason`), i
`between(start, end)`, el mateix per a tot un interval; totes dues, amb una sola consulta."""

import datetime
import re

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import Http404
from django.utils.translation import gettext as _

from . import audit
from .models import ClubDay
from .permissions import has_perm

SECTION = "calendar"
PERMISSION = f"settings.section.{SECTION}"  # AJ00-C
ADDED = "core.club_day.added"
REMOVED = "core.club_day.removed"
EDIT_DENIED = "core.club_day.edit_denied"
NAME_LENGTH = ClubDay._meta.get_field("name").max_length
# «26/03/2027 Divendres Sant»; entre la data i el nom també hi val un tabulador, «;», «,», «:» o
# «-». Un interval («26/03/2027-28/03/2027 Setmana Santa») no: només se'n
# desaria el primer dia.
LINE = re.compile(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})[\s;,:–-]+(?!.*\b\d{1,2}[/.-]\d)(\w.*)")
LINE_LENGTH = NAME_LENGTH + 20  # la data, uns quants separadors i el nom


def between(start: datetime.date, end: datetime.date) -> dict[datetime.date, ClubDay]:
    """Els dies marcats de l'interval, amb els dos extrems. El 29 de febrer només es repeteix els
    anys que en tenen. Si un dia en té dos, val el d'aquell any concret."""
    found = {}
    rows = ClubDay.objects.filter(Q(yearly=True) | Q(date__range=(start, end)))
    for row in rows.order_by("-yearly", "date"):
        for year in range(start.year, end.year + 1) if row.yearly else (row.date.year,):
            try:
                day = row.date.replace(year=year)
            except ValueError:
                continue
            if start <= day <= end:
                found[day] = row
    return found


def check_year(day: datetime.date) -> None:
    """Un any fora d'aquí és mal escrit (0207, 2207)."""
    if not 2000 <= day.year <= 2100:
        raise ValidationError(_("L'any %(year)s no és correcte.") % {"year": day.year})


def on(day: datetime.date) -> ClubDay | None:
    return between(day, day).get(day)


def can_edit(user) -> bool:
    return has_perm(user, PERMISSION, write=True)


def require_edit(by, request):
    """RN-RP-22: sense «Sí», «no trobat», i l'intent queda al registre."""
    if not can_edit(by):
        audit.record(EDIT_DENIED, actor=by, request=request)
        raise Http404


def _values(day: ClubDay) -> dict:
    return {"date": day.date.isoformat(), "name": day.name, "kind": day.kind, "yearly": day.yearly}


def add(rows, *, kind, yearly=False, by, request=None) -> list[ClubDay]:
    """Afegeix els dies `(data, nom)`, tots o cap."""
    require_edit(by, request)
    days, errors = _check(rows, kind, yearly)
    if errors:
        raise ValidationError([error for _index, error in errors])
    return _save(days, by, request)


def add_list(text, *, kind, yearly=False, by, request=None) -> list[ClubDay]:
    """Afegeix una llista enganxada, un dia per línia. Si una línia no s'entén o el dia ja hi és,
    ho diu de cada una i no desa res."""
    require_edit(by, request)
    rows, numbers, errors = [], [], []
    too_long = _("El nom pot tenir com a màxim %(max)s caràcters.") % {"max": NAME_LENGTH}
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        if len(line) > LINE_LENGTH:  # l'expressió regular hi trigaria segons
            errors.append((number, too_long))
            continue
        try:
            day, month, year, name = LINE.fullmatch(line).groups()
            rows.append((datetime.date(int(year), int(month), int(day)), name))
            numbers.append(number)
        except (AttributeError, ValueError):  # no té la forma, o la data no existeix (31/02)
            message = _(
                "«%(line)s» no s'entén. Escriu la data i el nom: 26/03/2027 Divendres Sant."
            )
            errors.append((number, message % {"line": line[:NAME_LENGTH]}))
    days, wrong = _check(rows, kind, yearly)
    errors += [(numbers[index], message) for index, message in wrong]
    if errors:
        raise ValidationError(
            [_("Línia %(n)s: %(error)s") % {"n": n, "error": error} for n, error in sorted(errors)]
        )
    if not days:
        raise ValidationError(_("Enganxa almenys un dia."))
    return _save(days, by, request)


def _check(rows, kind, yearly):
    """Els dies per desar i els errors `(posició, missatge)`: el dia ja hi és o el nom és llarg."""
    dates, every_year = {}, {}
    for known in ClubDay.objects.all():
        dates[known.date] = known.name
        if known.yearly:
            every_year[known.date.month, known.date.day] = known.name
    days, errors = [], []
    for index, (date, name) in enumerate(rows):
        try:
            check_year(date)
        except ValidationError as error:
            errors.append((index, error.message))
            continue
        name = " ".join(name.split())
        there = dates.get(date) or every_year.get((date.month, date.day))
        if there:
            error = _("El %(date)s ja hi és: %(name)s.")
            errors.append((index, error % {"date": f"{date:%d/%m/%Y}", "name": there}))
        elif len(name) > NAME_LENGTH:
            error = _("El nom pot tenir com a màxim %(max)s caràcters.")
            errors.append((index, error % {"max": NAME_LENGTH}))
        else:
            days.append(ClubDay(date=date, name=name, kind=kind, yearly=yearly))
            dates[date] = name
            if yearly:
                every_year[date.month, date.day] = name
    return days, errors


def _save(days, by, request):
    try:
        with transaction.atomic():
            for day in days:
                day.save()
                audit.record(ADDED, actor=by, target=day, new=_values(day), request=request)
    except IntegrityError:  # algú altre l'ha afegit entremig
        raise ValidationError(_("Algun d'aquests dies ja hi és. Torna-ho a provar.")) from None
    return days


def remove(pk, *, by, request=None) -> ClubDay:
    """Treu un dia. Cap sessió ni cap termini no en depenen: no es mou res."""
    require_edit(by, request)
    with transaction.atomic():
        day = ClubDay.objects.select_for_update().filter(pk=pk).first()
        if day is None:
            raise Http404
        audit.record(REMOVED, actor=by, target=day, old=_values(day), request=request)
        day.delete()
    return day
