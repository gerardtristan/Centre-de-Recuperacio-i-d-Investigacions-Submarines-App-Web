"""Disponibilitat dels instructors (ENC-171 (a); RN-M02-73): un dia, uns dies, unes hores o cada
setmana, i si la persona pot o no pot.

- **Mai el motiu.** No hi ha on escriure'l, ni aquí ni a la pantalla: podria ser una dada de salut.
- **Qui la veu i la canvia:** cada instructor, la seva; qui gestiona activitats (AC7 amb edició),
  la de tots. Per a qualsevol altre, «no trobat», també per a un instructor amb la d'un company.
- **Què diu d'una hora** (`state`): «no pot» si alguna fila que diu que no la toca; «pot» si les que
  diuen que sí la cobreixen sencera; si no, «no ho ha dit», que no vol dir disponible.
- **Canviar-la no treu ningú de cap sessió:** si una que ja dona deixa de quadrar, s'avisa qui
  gestiona activitats, sense dir-ne el nom (`_warn`).
- **Registre d'activitat:** només quan ho fa algú per un altre, i sense dir ni quan ni si pot.
- **Conservació** (`purge`, VC-97): el que ja ha passat s'esborra."""

import datetime

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.core import audit, business_settings, notices
from apps.core.models import Person
from apps.core.permissions import accounts_with_perm

from . import permissions, sessions
from .models import Activity, InstructorAvailability

CHANGED = "activities.instructor_availability.changed"
KEEP_KEY = "activities.availability_keep_days"  # VC-97
CAN, CANNOT, UNSAID = "can", "cannot", "unsaid"
DAY, WEEK = datetime.timedelta(days=1), datetime.timedelta(days=7)
MAX_ROWS = 200  # per persona: el que hi cap de sobres, i cap formulari no la fa créixer sense fi


# --- Qui -----------------------------------------------------------------------------------------


def manages(account) -> bool:
    return permissions.can(account, permissions.MANAGE)


def can_use(account, person) -> bool:
    """La seva, si és instructor i entra per l'administració; amb AC7, la de tots."""
    if not sessions.instructor_people().filter(pk=person.pk).exists():
        return False
    own = account.person_id == person.pk and permissions.can(
        account, permissions.ATTENDANCE, write=False
    )
    return own or manages(account)


def rows_of(person):
    return InstructorAvailability.objects.filter(person=person).order_by(
        "starts_on", "starts_at", "pk"
    )


# --- Què diu -------------------------------------------------------------------------------------


def _moment(day, time=None) -> datetime.datetime:
    return timezone.make_aware(datetime.datetime.combine(day, time or datetime.time.min))


def windows(row, first, last):
    """Els trams de `row`, amb hora, dels dies que hi ha entre `first` i `last`."""
    day, step = max(row.starts_on, first), WEEK if row.weekly else DAY
    if row.weekly:
        day += (row.starts_on.weekday() - day.weekday()) % 7 * DAY
    while day <= min(row.ends_on or last, last):
        until = _moment(day, row.ends_at) if row.ends_at else _moment(day + DAY)
        yield _moment(day, row.starts_at), until
        day += step


def state(rows, start, end) -> str:
    first, last = timezone.localdate(start), timezone.localdate(end)
    yes = []
    for row in rows:
        for window in windows(row, first, last):
            if window[0] < end and window[1] > start:
                if not row.can:
                    return CANNOT
                yes.append(window)
    covered = start
    for since, until in sorted(yes):
        if since <= covered:
            covered = max(covered, until)
    return CAN if covered >= end else UNSAID


def says(rows, day) -> tuple[str, str]:
    """El que ha dit d'un dia, per a una casella: l'estat del dia sencer i el text."""
    start, end, told = _moment(day), _moment(day + DAY), []
    for row in rows:
        if any(True for _window in windows(row, day, day)):
            text = _("Pot") if row.can else _("No pot")
            if row.starts_at:
                text = _("%(can)s de %(start)s a %(end)s") % {
                    "can": text, "start": f"{row.starts_at:%H:%M}", "end": f"{row.ends_at:%H:%M}",
                }  # fmt: skip
            told.append(text)
    return state(rows, start, end), ". ".join(told) or _("No ho ha dit")


def said(person) -> dict:
    """Què ha dit la persona de cada sessió que encara ha de donar: `{sessió: state}`."""
    rows = list(rows_of(person))
    future = sessions._future_sessions(timezone.now()).filter(instructors=person)
    future = future.select_related("activity", "place").order_by("starts_at", "pk")
    return {session: state(rows, session.starts_at, session.ends_at) for session in future}


def lessons(person, viewer) -> dict:
    """`said`, sense els esborranys per a qui no gestiona activitats (com al calendari)."""
    sees_drafts = manages(viewer)
    return {
        session: told
        for session, told in said(person).items()
        if sees_drafts or session.activity.status != Activity.Status.DRAFT
    }


def unsaid_count(account) -> int:
    """Cua de feina de l'Inici (MAN-91): les sessions que ha de donar i de què no ha dit si pot, les
    files de «Disponibilitat» amb el filtre «Sense dir si pots». Qui no és instructor, 0."""
    if not can_use(account, account.person):
        return 0
    return list(lessons(account.person, account).values()).count(UNSAID)


# --- Canviar-la ----------------------------------------------------------------------------------


def _open(person, by) -> Person:
    """La persona, bloquejada: qui confirma el quadrant també la bloqueja."""
    if not can_use(by, person):
        raise Http404
    return Person.objects.select_for_update().get(pk=person.pk)


def _done(person, before, by, request) -> None:
    if by.person_id != person.pk:
        audit.record(CHANGED, actor=by, target=person, request=request)
    changed = [s for s, now in said(person).items() if now not in (CAN, before.get(s))]
    if changed:
        _warn(person, changed, by)


def _warn(person, rows, by) -> None:
    title = _("Un instructor ha canviat quan pot, i dona una sessió que ja no hi quadra")
    start = timezone.localtime(rows[0].starts_at)
    text = ngettext(
        "És el %(day)s a les %(hour)s. Hi continua posat: mira si cal que la doni algú altre.",
        "Són %(n)s sessions; la primera, el %(day)s a les %(hour)s. Hi continua posat: mira si cal "
        "que les doni algú altre.",
        len(rows),
    ) % {"n": len(rows), "day": f"{start:%d/%m/%Y}", "hour": f"{start:%H:%M}"}
    url = reverse("administration:instructor_availability_person", args=[person.pk])
    for account in accounts_with_perm(permissions.MANAGE, write=True):
        if account.pk != by.pk:
            notices.create(account, title, text, url)


@transaction.atomic
def add(person, *, by, request=None, **fields) -> InstructorAvailability:
    """`fields`: `can`, `starts_on`, `ends_on`, `weekly`, `starts_at` i `ends_at` (les hores)."""
    locked = _open(person, by)
    row = InstructorAvailability(person=locked, **fields)
    if row.ends_on is None and not row.weekly:
        row.ends_on = row.starts_on
    if row.ends_on and row.ends_on < row.starts_on:
        raise ValidationError({"ends_on": _("L'últim dia no pot ser abans del primer.")})
    if (row.ends_on or row.starts_on) < timezone.localdate():
        raise ValidationError({"starts_on": _("Aquest dia ja ha passat.")})
    if (row.starts_at is None) != (row.ends_at is None):
        raise ValidationError(_("Escriu les dues hores, o deixa-les buides per a tot el dia."))
    if row.starts_at is not None and row.ends_at <= row.starts_at:
        raise ValidationError({"ends_at": _("L'hora de final ha de ser després de la d'inici.")})
    if rows_of(locked).count() >= MAX_ROWS:
        raise ValidationError(_("Ja n'hi ha massa: esborra'n alguna abans d'afegir-ne més."))
    before = said(locked)
    row.save()
    _done(locked, before, by, request)
    return row


@transaction.atomic
def remove(pk, *, by, request=None) -> Person:
    """L'esborra i torna de qui era. La d'un altre, o una que no existeix, «no trobat»."""
    row = InstructorAvailability.objects.select_related("person").filter(pk=pk).first()
    if row is None:
        raise Http404
    locked = _open(row.person, by)
    before = said(locked)
    row.delete()
    _done(locked, before, by, request)
    return locked


# --- Conservació ---------------------------------------------------------------------------------


@transaction.atomic
def purge(today=None) -> int:
    """La tasca diària: esborra les files acabades fa més dies que l'ajust i les de qui ja no fa
    classe. D'una que es repeteix sense final, n'avança l'inici: el passat no es guarda."""
    days = business_settings.get(KEEP_KEY)
    kept = (today or timezone.localdate()) - days * DAY
    gone = Q(ends_on__lt=kept) | ~Q(person__in=sessions.instructor_people())
    deleted, _models = InstructorAvailability.objects.filter(gone).delete()
    old = InstructorAvailability.objects.select_for_update()
    for row in old.filter(weekly=True, starts_on__lt=kept):
        row.starts_on += -((row.starts_on - kept) // WEEK) * WEEK
        if row.ends_on and row.starts_on > row.ends_on:
            row.delete()
            deleted += 1
        else:
            row.save(update_fields=["starts_on"])
    return deleted
