"""Canviar una activitat de data des del calendari (ENC-165 (c), decisió 134).

Cap regla nova: la mouen els serveis de sempre (`sessions.update_session` i
`services.update_activity`), que porten els avisos, el material i el registre. Aquí només es diu què
es mou: totes les sessions que encara no s'han fet, els mateixos dies i amb la mateixa hora, i les
dates de l'activitat. Si ja se n'ha fet alguna, el dia d'inici es queda. **Tot o res.**

**Mirar què passarà** (`preview`) és moure-la de debò i desfer-ho: el que es veu abans és el que
passarà. `stamp` n'és l'empremta, i `move` només desa si torna a sortir la mateixa: si algú ha
canviat l'activitat, o ha aparegut un xoc, s'ha de tornar a mirar."""

import datetime
import hashlib
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import club_calendar

from . import extensions, month, notifications, permissions, series, services, sessions
from .calendar import Calendar
from .models import Enrolment, Session
from .reassign import version


@dataclass
class Effects:
    days: set  # els dies nous
    sessions: int
    begun: bool
    people: int
    clashes: list[str]
    material: list[str]
    stamp: str


def _state(activity) -> list:
    """El que algú pot haver canviat des que s'ha mirat."""
    held = activity.sessions.prefetch_related("instructors").order_by("pk")
    dates = [activity.starts_on, activity.ends_on, activity.registration_closes_at]
    return [*dates, activity.status, activity.place_name, [(s.pk, version(s)) for s in held]]


def _shifted(moment, days) -> datetime.datetime:
    """La mateixa hora de Barcelona, `days` dies després; mai una que ja ha passat."""
    local = timezone.localtime(moment)
    moved = series.moment(local.date() + datetime.timedelta(days=days), local.time())
    if moved <= timezone.now():
        raise ValidationError(_("Amb aquesta data, una sessió quedaria a una hora ja passada."))
    return moved


def _clashes(calendar, activity) -> list[str]:
    marked = club_calendar.between(calendar.start, calendar.end)
    mine = [entry for entry in calendar.entries if entry.activity == activity]
    told = _("El %(date)s és al calendari del club (%(reason)s).")
    found = [
        told % {"date": f"{day:%d/%m/%Y}", "reason": marked[day].reason}
        for day in sorted({entry.day for entry in mine} & marked.keys())
    ]
    text = _("%(kind)s: %(who)s, alhora a «%(one)s» i a «%(other)s» (%(when)s).")
    for clash in calendar.clashes:
        if activity.pk in clash["activitats"]:
            one, other = (side["titol"] for side in clash["sessions"])
            told = {"kind": clash["mena"], "who": clash["qui"], "when": clash["quan"]}
            found.append(text % (told | {"one": one, "other": other}))
    return found


def _apply(activity, day, *, by, granted, reason="", request=None) -> Effects:
    permissions.require(by, permissions.MANAGE)
    # Com `sessions`: primer les sessions i després l'activitat. Una d'afegida entremig ja canvia
    # l'empremta.
    list(Session.objects.select_for_update().filter(activity=activity).order_by("pk"))
    locked = sessions.lock_editable(activity)
    if not month.movable(locked):
        raise ValidationError(_("Totes les sessions ja s'han fet: no hi ha res per moure."))
    days = (day - month.day_of(locked)).days
    if not days:
        raise ValidationError(_("Ja és aquest dia: tria'n un altre."))
    if day < timezone.localdate():
        raise ValidationError(_("Aquest dia ja ha passat."))
    seen, left = _state(locked), month.pending(locked)
    begun = month.begun(locked)
    who, notices = {"by": by, "request": request}, []
    # Si es retarda, primer l'última: una peça que es repeteix cada sessió troba el dia ja lliure.
    for session in left if days < 0 else reversed(left):
        starts, ends = _shifted(session.starts_at, days), _shifted(session.ends_at, days)
        sessions.update_session(session, starts_at=starts, ends_at=ends, notify=False, **who)
        notices += [f"{timezone.localtime(starts):%d/%m}: {text}" for text in session.date_notices]
    delta = datetime.timedelta(days=days)
    fields = {"ends_on": locked.ends_on + delta}
    if not begun:
        fields["starts_on"] = locked.starts_on + delta
    services.update_activity(locked, reason=reason, **fields, **who)  # un sol avís als inscrits
    notices += locked.date_notices
    material = extensions.calendar_material()
    reserved = material and material.reserved(by, locked, permissions=granted)
    if reserved:
        notices.insert(0, _("Material reservat: %(items)s.") % {"items": ", ".join(reserved)})
    moved = {timezone.localdate(session.starts_at) for session in left} or {day}
    calendar = Calendar(by, day, max(locked.ends_on, *moved), permissions=granted)
    clashes, people = _clashes(calendar, locked), 0
    if locked.status in notifications.LIVE:
        people = Enrolment.objects.filter(activity=locked, status__in=Enrolment.OCCUPYING).count()
    shown = repr((seen, day, people, clashes, notices))
    stamp = hashlib.sha256(shown.encode()).hexdigest()[:16]
    return Effects(moved, len(left), begun, people, clashes, notices, stamp)


def preview(activity, day, *, by, granted) -> Effects:
    """Què passaria si l'activitat passés a `day`. No queda res desat ni cap correu a la cua."""
    with transaction.atomic():
        effects = _apply(activity, day, by=by, granted=granted)
        transaction.set_rollback(True)
    return effects


@transaction.atomic
def move(activity, day, *, seen, reason, by, granted, request=None) -> Effects:
    """La mou, si passa exactament el que s'ha vist (`seen`, l'empremta de `preview`)."""
    reason = (reason or "").strip()
    effects = _apply(activity, day, by=by, granted=granted, reason=reason, request=request)
    if effects.stamp != seen:
        raise ValidationError(
            _("Alguna cosa ha canviat mentrestant. No s'ha desat res: torna a mirar què passarà.")
        )
    if effects.people and not reason:
        raise ValidationError(_("Escriu el motiu: hi ha persones inscrites."))
    return effects
