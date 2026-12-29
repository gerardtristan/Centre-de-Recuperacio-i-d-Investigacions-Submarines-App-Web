"""Quatre setmanes del calendari de l'administració, cada activitat un sol cop (ENC-165 (c),
decisió 134).

- **El seu dia** (`day_of`): el que comença; si ja se n'ha fet alguna sessió, el de la primera que
  falta. És el dia que es canvia en moure-la.
- **Qui hi veu què:** amb AC7, totes, també els esborranys; l'instructor, només les activitats on fa
  classe, al dia de la seva primera sessió d'aquestes setmanes (`calendar.Calendar`)."""

import datetime

from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from . import states, traits
from .calendar import COURSE, S
from .models import Activity, Enrolment, Session


def pending(activity) -> list[Session]:
    """Les sessions que encara no s'han fet, per hora."""
    now = timezone.now()
    found = [s for s in activity.sessions.all() if not s.cancelled and s.starts_at > now]
    return sorted(found, key=lambda session: (session.starts_at, session.pk))


def begun(activity) -> bool:
    """Ja se n'ha fet alguna sessió."""
    held = [s for s in activity.sessions.all() if not s.cancelled]
    return len(pending(activity)) < len(held)


def day_of(activity) -> datetime.date:
    left = pending(activity)
    if left and begun(activity):
        return timezone.localdate(left[0].starts_at)
    return activity.starts_on


def movable(activity) -> bool:
    """Ni feta ni cancel·lada, i amb alguna cosa per fer: si té sessions, alguna que falta."""
    return states.is_editable(activity) and bool(pending(activity) or not begun(activity))


def _on_their_day(calendar) -> list[tuple]:
    if not calendar.manages:
        first = {}
        for entry in calendar.entries:
            first.setdefault(entry.activity.pk, (entry.day, entry.activity))
        return list(first.values())
    dates = (calendar.start, calendar.end)
    soon = Session.objects.filter(cancelled=False, starts_at__date__range=dates)
    found = (
        Activity.objects.filter(Q(starts_on__range=dates) | Q(pk__in=soon.values("activity")))
        .exclude(status=S.CANCELLED)
        .select_related("outing_type")
        .prefetch_related("sessions")
        .order_by("title", "pk")
    )
    placed = [(day_of(activity), activity) for activity in found]
    return [(day, a) for day, a in placed if calendar.start <= day <= calendar.end]


def _taken(activities) -> dict[int, int]:
    rows = Enrolment.objects.filter(activity__in=activities, status__in=Enrolment.OCCUPYING)
    return dict(rows.values_list("activity").annotate(n=Count("pk")))


def _status(activity, taken) -> tuple[str, str]:
    """El de la peça i el nom. Els altres estats hi surten amb el seu nom."""
    if activity.status == S.DRAFT:
        return "esborrany", activity.get_status_display()
    if activity.status in (S.DONE, S.CLOSED):
        return "feta", _("Feta")
    if activity.status != S.OPEN:
        return activity.status, activity.get_status_display()
    if traits.has(activity, "has_enrolment") and taken >= activity.max_places:
        return "plena", _("Plena")
    return "oberta", _("Oberta")


def by_day(calendar, *, move=False) -> dict:
    """Les activitats de cada dia, com les pinta `core/calendari/_mes.html`. Amb `move`, també
    l'enllaç per canviar-les de data."""
    placed, days = _on_their_day(calendar), {}
    taken = _taken([activity for _day, activity in placed])
    for day, activity in placed:
        course = activity.kind == COURSE
        status, name = _status(activity, taken.get(activity.pk, 0))
        url = ""
        if move and movable(activity):
            url = reverse("administration:activity_move", args=[activity.pk])
        days.setdefault(day, []).append(
            {
                "titol": activity.title,
                "url": calendar.url(activity),
                "tipus": "curs" if course else "activitat",
                "tipus_nom": activity.get_kind_display() if course else activity.outing_type.name,
                "estat": status,
                "estat_nom": name,
                "moure_url": url,
            }
        )
    return days
