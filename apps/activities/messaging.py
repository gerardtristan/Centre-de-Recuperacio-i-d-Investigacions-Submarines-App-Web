"""Recordatoris i missatge del responsable als inscrits (T-M02-21; RN-M02-19; AC15).

- **Recordatoris** (`send_reminders`, a la cua): uns dies abans de cada sessió d'un curs o de cada
  sortida (ajust `activities.reminder_days_before`; 2 d'entrada; 0 = el mateix dia), cada inscrit
  **confirmat** rep un correu amb el dia, l'hora i el lloc. Un sol recordatori per sessió o
  sortida: la data d'enviament queda desada i una segona passada no torna a enviar res. El d'una
  classe de reforç només el rep l'alumne del reforç.
- **Missatge als inscrits** (`send_message`; AC15): un text del responsable a tothom qui té plaça
  a l'activitat (confirmats, pendents de pagament i amb una plaça oferta). És d'un sol sentit: les
  respostes van al correu del club. Al registre d'activitat queda qui l'ha enviat, quan i a
  quants; el text no (ja és a la cua de correu). **Sense dades de salut.**

**Concrecions d'implementació** (dins de les regles; al diari de la T-M02-21)

- El recordatori va als confirmats; qui encara no ha pagat ja rep els avisos del seu termini.
- Qui s'inscriu després que hagi sortit el recordatori no el rep.

**Fora d'aquesta peça:** l'anunci als socis en publicar una activitat (P-M02-B pas 5): és un
enviament massiu, que necessita les regles de butlletí de la 00 (tandes i consentiment), que
encara no existeixen. I l'avís a la safata de l'app (P-77).
"""

import datetime

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit

from . import notifications, permissions, services
from .models import Activity, Enrolment, Session

S = Enrolment.Status
A = Activity.Status
MESSAGE_SENT = "activities.message.sent"
MAX_MESSAGE = 2000
REMINDABLE = (A.OPEN, A.REGISTRATION_CLOSED, A.IN_PROGRESS)
WITH_PLACE = (S.CONFIRMED, S.PENDING_PAYMENT, S.OFFERED)


def reminder_days() -> int:
    return int(services.setting(services.REMINDER_DAYS_KEY))


def _confirmed(activity, session=None):
    rows = Enrolment.objects.filter(activity=activity, status=S.CONFIRMED)
    if session is not None and session.reinforcement_for_id:
        rows = rows.filter(pk=session.reinforcement_for_id)
    return rows.select_related("person", "activity")


@transaction.atomic
def _remind_session(session_id, now) -> int:
    session = (
        Session.objects.select_for_update(of=("self",))
        .select_related("activity")
        .get(pk=session_id)
    )
    if session.reminder_sent_at is not None or session.cancelled:
        return 0
    sent = 0
    for row in _confirmed(session.activity, session):
        if notifications.reminder(row, when=session.starts_at, location=session.location):
            sent += 1
    session.reminder_sent_at = now
    session.save(update_fields=["reminder_sent_at"])
    return sent


@transaction.atomic
def _remind_outing(activity_id, now) -> int:
    activity = Activity.objects.select_for_update(of=("self",)).get(pk=activity_id)
    if activity.reminder_sent_at is not None or activity.status not in REMINDABLE:
        return 0
    sent = 0
    for row in _confirmed(activity):
        if notifications.reminder(row, when=None, location=activity.meeting_point):
            sent += 1
    activity.reminder_sent_at = now
    activity.save(update_fields=["reminder_sent_at"])
    return sent


def send_reminders(now=None) -> int:
    """Envia els recordatoris que toquen avui. Torna quants correus ha posat a la cua."""
    now = now or timezone.now()
    day = timezone.localdate(now) + datetime.timedelta(days=reminder_days())
    start = timezone.make_aware(datetime.datetime.combine(day, datetime.time.min))
    end = start + datetime.timedelta(days=1)
    sent = 0
    sessions = Session.objects.filter(
        cancelled=False,
        reminder_sent_at=None,
        starts_at__gte=start,
        starts_at__lt=end,
        activity__status__in=REMINDABLE,
    ).values_list("pk", flat=True)
    for session_id in list(sessions):
        sent += _remind_session(session_id, now)
    outings = Activity.objects.filter(
        kind=Activity.Kind.OUTING, status__in=REMINDABLE, starts_on=day, reminder_sent_at=None
    ).values_list("pk", flat=True)
    for activity_id in list(outings):
        sent += _remind_outing(activity_id, now)
    return sent


def recipients(activity):
    """Qui rep un missatge del responsable: tothom qui té plaça a l'activitat."""
    return Enrolment.objects.filter(activity=activity, status__in=WITH_PLACE).select_related(
        "person", "activity"
    )


def send_message(activity, *, by, text, request=None) -> int:
    """El responsable escriu als inscrits (AC15). Torna a quantes persones s'ha enviat."""
    permissions.require(by, permissions.MESSAGE, activity, request=request)
    text = (text or "").strip()
    if not text:
        raise ValidationError(_("Cal escriure el missatge."))
    if len(text) > MAX_MESSAGE:
        raise ValidationError(
            _("El missatge no pot passar de %(max)s caràcters.") % {"max": MAX_MESSAGE}
        )
    if activity.status in (A.DRAFT, A.CANCELLED):
        raise ValidationError(_("No es pot enviar cap missatge d'aquesta activitat."))
    with transaction.atomic():
        sent = 0
        for row in recipients(activity):
            if notifications.message(row, text=text):
                sent += 1
        audit.record(
            MESSAGE_SENT,
            actor=by,
            target=activity,
            details={"recipients": sent, "length": len(text)},
            request=request,
        )
    return sent
