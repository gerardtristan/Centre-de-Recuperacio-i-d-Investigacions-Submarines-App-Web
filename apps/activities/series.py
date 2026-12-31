"""Sessions que es repeteixen (ENC-170, decisió 134): «cada dimarts, 6 sessions».

`propose` diu els dies i quins s'ha saltat perquè són al calendari del club; no desa res. `add` les
desa totes o cap amb `sessions.add_session`: el mateix permís (AC7 amb edició), les mateixes regles
i una entrada al registre per sessió. Un cop desades són sessions com les altres: treure un festiu
no en mou cap."""

import datetime

from django.core.exceptions import ValidationError
from django.db import transaction
from django.forms.utils import from_current_timezone
from django.utils.timezone import localtime
from django.utils.translation import gettext as _

from apps.core import club_calendar

from . import notifications, permissions, sessions
from .models import Session

# Integritat, no negoci: un any de setmanes. Més en una sola acció és un número mal escrit, i cada
# sessió s'ha de cancel·lar d'una en una.
MAX = 52
WEEK = datetime.timedelta(weeks=1)


def propose(weekday: int, first: datetime.date, count: int):
    """Els `count` dies des de `first` que cauen en `weekday` (0, dilluns) i, a part, els que s'ha
    saltat: `(dies, [(dia, motiu)])`. Mira com a màxim un any més enllà dels que calen."""
    day = first + datetime.timedelta(days=(weekday - first.weekday()) % 7)
    marked = club_calendar.between(day, day + (count + MAX) * WEEK)
    days, skipped = [], []
    for _n in range(count + MAX):
        if len(days) == count:
            break
        if day in marked:
            skipped.append((day, marked[day].reason))
        else:
            days.append(day)
        day += WEEK
    return days, skipped


def moment(day: datetime.date, hour: datetime.time) -> datetime.datetime:
    """Aquella hora de Barcelona aquell dia, també passat un canvi d'hora. La que el canvi es menja
    o repeteix no se sap quina és: es diu, i no es desa."""
    try:
        return from_current_timezone(datetime.datetime.combine(day, hour))
    except ValidationError:
        text = _(
            "El %(date)s hi ha el canvi d'hora, i les %(hour)s no hi són o hi són dues vegades."
        )
        raise ValidationError(text % {"date": f"{day:%d/%m/%Y}", "hour": f"{hour:%H:%M}"}) from None


@transaction.atomic
def add(
    activity, moments, *, by, kind, place, is_practice=False, instructors_needed=1,
    instructors=(), request=None,
) -> list[Session]:  # fmt: skip
    """Desa una sessió per a cada `(comença, acaba)`. Si ja hi són totes, idèntiques (dos clics
    seguits), no fa res i torna una llista buida; si només n'hi ha alguna, ho diu i no en desa cap.
    Una que canvia en res (l'hora final, un altre instructor) és una altra sessió, i s'afegeix."""
    permissions.require(by, permissions.MANAGE)
    if not 0 < len(moments) <= MAX:
        raise ValidationError(_("Una sèrie té d'1 a %(max)s sessions.") % {"max": MAX})
    locked = sessions.lock_editable(activity)
    wanted, people = {tuple(pair) for pair in moments}, {person.pk for person in instructors}
    same = locked.sessions.filter(
        kind=kind, place=place, is_practice=is_practice, instructors_needed=instructors_needed,
        cancelled=False, reinforcement_for=None,
        starts_at__in=[start for start, _end in wanted],
    ).prefetch_related("instructors")  # fmt: skip
    there = wanted & {
        (session.starts_at, session.ends_at)
        for session in same
        if {person.pk for person in session.instructors.all()} == people
    }
    if there == wanted:
        return []
    if there:
        days = ", ".join(f"{localtime(start):%d/%m/%Y}" for start, _end in sorted(there))
        text = _("Ja hi ha una sessió igual aquests dies: %(days)s. No se n'ha desat cap.")
        raise ValidationError(text % {"days": days})
    added = [
        sessions.add_session(
            locked, starts_at=start, ends_at=end, kind=kind, place=place, is_practice=is_practice,
            instructors_needed=instructors_needed, instructors=instructors, by=by,
            request=request, notify=False,
        )
        for start, end in moments
    ]  # fmt: skip
    notifications.notify_activity_change(locked)  # RN-M02-18: un avís per desat, no un per sessió
    return added
