"""Avisos per correu a l'alumne (T-M02-21, primera part; RN-M02-19; P-M02-F passos 4 a 6).

- **Recordatori** (`send_reminders`, tasca diària): als inscrits confirmats, els dies de l'ajust
  `activities.reminder_days_before` (VC-23) abans de cada sessió d'un curs o de cada sortida. Una
  sessió de reforç només a l'alumne del reforç.
- **Resultat** (`notify_outcome`): apte o no apte, sense el motiu (en parla l'instructor).
- **Certificat** (`notify_certificate`): el número; el certificat es descarrega a la plataforma.
- **Reforç** (`notify_reinforcement`): les dates, les hores, el lloc i el preu de les classes.

L'adreça és la de `members.recipients.email_for` (el representant, si és menor); sense adreça, no
s'envia res. Cap dada d'altres persones; mai dades de salut ni adjunts. Cada correu a l'alumne
porta el seu avís a la safata del compte personal (RN-M02-19; ENC-004): només el títol de
l'activitat, sense cap detall del correu.
"""

import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.accounts.invitations import has_active_personal_account
from apps.core import audit, business_settings, charges, mail, notices
from apps.core.permissions import accounts_with_perm
from apps.members import recipients

from . import batches, permissions
from .models import Activity, Enrolment, ReminderSent, Session

REMINDER_DAYS = "activities.reminder_days_before"  # VC-23
REMINDER = "recordatori-activitat"
OUTCOME = "resultat-curs"
CERTIFICATE = "certificat-emes"
REINFORCEMENT = "reforc-confirmat"
MESSAGE_SENT = "activities.message.sent"
LIVE = (Activity.Status.OPEN, Activity.Status.REGISTRATION_CLOSED, Activity.Status.IN_PROGRESS)


def _notice(template, person, context) -> None:
    """L'avís a la safata que acompanya el correu (ENC-004): el títol de l'activitat i prou."""
    notices.create_for_person(
        person,
        NOTICE_TITLES[template] % {"title": context["title"]},
        _("Els detalls són al correu que t'hem enviat."),
        url=reverse("activities:mine"),
    )


def _send(template, person, context) -> bool:
    to = recipients.email_for(person)
    if not to:
        return False
    if mail.queue_email(template, to=to, person=person, context=context) is None:
        return False
    _notice(template, person, context)
    return True


def _confirmed(activity):
    return Enrolment.objects.filter(activity=activity, status=Enrolment.Status.CONFIRMED)


def _remind(enrolment, session, context) -> bool:
    """Un recordatori un sol cop: la fila de `ReminderSent` i el correu van junts; si la fila ja hi
    és (restricció única), no s'envia res. Sense adreça, ni fila ni correu."""
    to = recipients.email_for(enrolment.person)
    if not to:
        return False
    try:
        with transaction.atomic():
            ReminderSent.objects.create(
                enrolment=enrolment, session=session, kind=ReminderSent.Kind.REMINDER
            )
            mail.queue_email(REMINDER, to=to, person=enrolment.person, context=context)
            _notice(REMINDER, enrolment.person, context)
    except IntegrityError:
        return False
    return True


def send_reminders(today=None) -> int:
    """Els recordatoris d'avui. Torna quants correus s'han posat a la cua. Idempotent: tornar-la
    a executar no envia cap recordatori que ja s'hagi enviat. Cada un va per separat: l'error d'un
    no atura els altres (MAN-92), que l'endemà ja no es mirarien."""
    today = today or timezone.localdate()
    day = today + datetime.timedelta(days=business_settings.get(REMINDER_DAYS, today))
    start = timezone.make_aware(datetime.datetime.combine(day, datetime.time.min))
    due = {}  # (inscripció, sessió): el que necessita `_remind`
    sessions = Session.objects.filter(
        cancelled=False, activity__status__in=LIVE, starts_at__gte=start,
        starts_at__lt=start + datetime.timedelta(days=1),
    ).select_related("activity", "place", "reinforcement_for__person")  # fmt: skip
    for session in sessions:
        context = {
            "title": session.activity.title, "day": day,
            "time": timezone.localtime(session.starts_at).strftime("%H:%M"),
            "place": session.place.name,
        }  # fmt: skip
        if session.reinforcement_for_id:
            rows = [session.reinforcement_for]
        else:
            rows = _confirmed(session.activity).select_related("person")
        due |= {(row.pk, session.pk): (row, session, context) for row in rows}
    outings = Activity.objects.filter(
        kind=Activity.Kind.ACTIVITY, status__in=LIVE, starts_on=day
    ).select_related("place")
    for outing in outings:
        context = {"title": outing.title, "day": day, "time": "",
                   "place": outing.place_name}  # fmt: skip
        rows = _confirmed(outing).select_related("person")
        due |= {(row.pk, None): (row, None, context) for row in rows}
    what = "Recordatori (inscripció, sessió)"
    return sum(batches.one_by_one(due, lambda key: _remind(*due[key]), what))


def notify_outcome(outcome) -> bool:
    enrolment = outcome.enrolment
    context = {"title": enrolment.activity.title, "passed": outcome.result == outcome.Result.PASS}
    return _send(OUTCOME, enrolment.person, context)


def notify_certificate(outcome) -> bool:
    enrolment = outcome.enrolment
    context = {"title": enrolment.activity.title, "number": outcome.certificate_number}
    return _send(CERTIFICATE, enrolment.person, context)


def notify_reinforcement(proposal, sessions) -> bool:
    enrolment = proposal.enrolment
    items = [
        {"day": timezone.localdate(s.starts_at),
         "time": timezone.localtime(s.starts_at).strftime("%H:%M"), "place": s.place.name}
        for s in sessions
    ]  # fmt: skip
    amount = charges.euros(proposal.price_cents) if proposal.price_cents else ""
    context = {"title": enrolment.activity.title, "sessions": items, "amount": amount}
    return _send(REINFORCEMENT, enrolment.person, context)


# --- T-M02-21b: inscripció, programa i missatge ------------------------------------------------

CONFIRMED = "confirmacio-inscripcio"
PAYMENT = "termini-pagament"
OFFER = "oferta-placa"
CANCELLED = "cancellacio-inscripcio"
LEAVE_REQUEST = "sollicitud-baixa-activitat"  # R18-10 (RN-M02-67)
LEAVE_ANSWER = "resposta-baixa-activitat"  # ENC-076 (P-1136 C)
CHANGE = "canvi-programa"
MESSAGE = "missatge-activitat"
MAX_SUBJECT = 120
MAX_BODY = 4000

# ENC-004: el títol de l'avís a la safata de cada correu a l'alumne (etiquetes de la interfície).
NOTICE_TITLES = {
    REMINDER: gettext_lazy("Recordatori: %(title)s"),
    OUTCOME: gettext_lazy("Resultat: %(title)s"),
    CERTIFICATE: gettext_lazy("Certificat: %(title)s"),
    REINFORCEMENT: gettext_lazy("Classes de reforç: %(title)s"),
    CONFIRMED: gettext_lazy("Inscripció confirmada: %(title)s"),
    PAYMENT: gettext_lazy("Termini per pagar: %(title)s"),
    OFFER: gettext_lazy("Tens una plaça oferta: %(title)s"),
    CANCELLED: gettext_lazy("Inscripció cancel·lada: %(title)s"),
    LEAVE_ANSWER: gettext_lazy("Resposta a la teva baixa: %(title)s"),
    CHANGE: gettext_lazy("Canvi de programa: %(title)s"),
    MESSAGE: gettext_lazy("Missatge de l'organització: %(title)s"),
}


def _once(enrolment, kind, template, context) -> bool:
    """Un avís del cicle de la inscripció un sol cop (com el recordatori): la fila de
    `ReminderSent` i el correu van junts; si ja hi és, no s'envia res."""
    to = recipients.email_for(enrolment.person)
    if not to:
        return False
    try:
        with transaction.atomic():
            ReminderSent.objects.create(enrolment=enrolment, session=None, kind=kind)
            # T-DX-265 (P-944, B): convidat o taulell, l'avís de l'RGPD al primer correu.
            third_party = enrolment.channel != Enrolment.Channel.ACCOUNT
            mail.queue_email(
                template, to=to, person=enrolment.person, context=context, third_party=third_party
            )
            _notice(template, enrolment.person, context)
    except IntegrityError:
        return False
    return True


def on_confirmed(sender, enrolment, **kwargs) -> None:
    """Subscriptor de `extensions.enrolment_confirmed`: pagada, gratuïta o oferta acceptada."""
    activity = enrolment.activity
    context = {"title": activity.title, "starts_on": activity.starts_on}
    _once(enrolment, ReminderSent.Kind.CONFIRMED, CONFIRMED, context)


def notify_payment(enrolment, *, again=False) -> bool:
    """La plaça reservada i el termini per pagar-la. Sense compte personal actiu (un convidat, web o
    del taulell), la pantalla de pagament demana sessió: ja rep l'enllaç segur de convidat. `again`:
    el termini torna a comptar després d'una revisió; l'avís de la safata el posa el 05b."""
    if not enrolment.charge_id or not has_active_personal_account(enrolment.person):
        return False
    link = settings.PUBLIC_SITE_URL + reverse("payments:charge", args=[enrolment.charge_id])
    context = {
        "title": enrolment.activity.title, "amount": charges.euros(enrolment.price_cents),
        "due_at": timezone.localtime(enrolment.payment_due_at), "link": link,
    }  # fmt: skip
    if again:
        to = recipients.email_for(enrolment.person)
        return bool(to) and mail.queue_email(
            PAYMENT, to=to, person=enrolment.person, context=context
        ) is not None  # fmt: skip
    return _once(enrolment, ReminderSent.Kind.PAYMENT, PAYMENT, context)


def notify_offer(enrolment) -> bool:
    context = {"title": enrolment.activity.title,
               "expires_at": timezone.localtime(enrolment.offer_expires_at)}  # fmt: skip
    return _once(enrolment, ReminderSent.Kind.OFFER, OFFER, context)


def notify_cancelled(enrolment, *, by_club, reason="") -> bool:
    context = {"title": enrolment.activity.title, "by_club": by_club,
               "reason": reason if by_club else ""}  # fmt: skip
    return _once(enrolment, ReminderSent.Kind.CANCELLED, CANCELLED, context)


def notify_leave_request(enrolment, *, paid) -> int:
    """R18-10 (RN-M02-67): la sol·licitud de baixa d'un soci fora de termini, a qui la pot respondre
    (AC31, P-1136 C; surt de la matriu vigent, mai d'un rol escrit al codi). Sense el motiu, que és
    text lliure del soci: és a la pantalla."""
    context = {
        "title": enrolment.activity.title, "starts_on": enrolment.activity.starts_on,
        "name": f"{enrolment.person.first_name} {enrolment.person.last_name}".strip(),
        "paid": paid,
        "link": settings.PUBLIC_SITE_URL + reverse("administration:leave_requests"),
    }  # fmt: skip
    sent = 0
    for account in accounts_with_perm(permissions.LEAVE_REQUESTS, write=True):
        if account.notification_email:
            mail.queue_email(
                LEAVE_REQUEST, to=account.notification_email, person=account.person,
                context=context,
            )  # fmt: skip
            sent += 1
    return sent


def notify_payment_reverted(charge) -> int:
    """P-1087 A (decisió 131): s'ha anul·lat el pagament a mà d'una inscripció, o d'un reforç seu, i
    el càrrec torna a ser pendent. La inscripció no canvia sola: l'avís va a qui la porta (AC5 sobre
    aquella activitat)."""
    own = Q(charge=charge) | Q(reinforcement_requests__charge=charge)
    enrolment = Enrolment.objects.filter(own).select_related("activity").first()
    if enrolment is None:
        return 0
    return notices.send_to_editors(
        permissions.ENROL_IN_PERSON,
        mail.PAYMENT_REVERTED,
        {"what": "enrolment", "concept": charge.concept, "charge_id": charge.pk},
        title=_("El pagament s'ha anul·lat i el càrrec torna a estar pendent"),
        text=_("Inscripció a «%(title)s». No canvia sola: decideix si es manté.")
        % {"title": enrolment.activity.title},
        url=reverse("administration:activity_participants", args=[enrolment.activity_id]),
        obj=enrolment.activity,
    )


def notify_leave_answer(leave) -> bool:
    """ENC-076 (P-1136 C): la resposta del club a qui va demanar la baixa, amb el motiu."""
    row = leave.enrolment
    context = {"title": row.activity.title, "reason": leave.decision_reason,
               "accepted": leave.status == leave.Status.ACCEPTED}  # fmt: skip
    return _send(LEAVE_ANSWER, row.person, context)


def _rows(activity, statuses):
    return Enrolment.objects.filter(activity=activity, status__in=statuses).select_related("person")


def notify_change(session) -> int:
    """CA-M02-20: un canvi d'horari o de lloc d'una sessió (o una sessió cancel·lada) d'una
    activitat oberta o posterior, a qui diu la RN-M02-18: `confirmed`, `pending_payment` i
    `offered`, mai la llista d'espera. Cada canvi és un avís nou."""
    activity = session.activity
    if activity.status not in LIVE:
        return 0
    context = {
        "title": activity.title, "day": timezone.localdate(session.starts_at),
        "time": timezone.localtime(session.starts_at).strftime("%H:%M"),
        "place": session.place.name, "cancelled": session.cancelled,
    }  # fmt: skip
    rows = _rows(activity, Enrolment.OCCUPYING)
    if session.reinforcement_for_id:
        rows = [session.reinforcement_for]
    return sum(_send(CHANGE, row.person, context) for row in rows)


def notify_activity_change(activity) -> int:
    """RN-M02-18 i L-M02-04: han canviat les dates, el lloc, el punt de trobada o el programa. El
    mateix correu que `notify_change` i a la mateixa gent, amb el text de tota l'activitat."""
    if activity.status not in LIVE:
        return 0
    context = {
        "title": activity.title, "starts_on": activity.starts_on, "ends_on": activity.ends_on,
        "place": activity.place_name,
        "meeting_point": activity.meeting_point,
    }  # fmt: skip
    rows = _rows(activity, Enrolment.OCCUPYING)
    return sum(_send(CHANGE, row.person, context) for row in rows)


def notify_instructors_changed(changes, absent=None, *, enrolled=True) -> None:
    """ENC-165 (b): ha canviat qui dona unes sessions; `changes` són parelles (sessió, qui hi entra)
    i `absent`, qui en surt. A cada instructor, un avís a la safata del compte d'administrador, amb
    les seves sessions i cap altre nom. Als inscrits, el de la RN-M02-18, un per activitat i sense
    dir qui la dona (P-1331); el d'un reforç, només al seu alumne. D'un esborrany, cap. Amb
    `enrolled=False` (el quadrant, P-1385), als inscrits no se'ls diu res."""
    changes = [(s, person) for s, person in changes if s.activity.status in LIVE]
    for session, person in changes:
        start, end = timezone.localtime(session.starts_at), timezone.localtime(session.ends_at)
        text = _("%(day)s, de %(start)s a %(end)s, a %(place)s.") % {
            "day": f"{start:%d/%m/%Y}", "start": f"{start:%H:%M}", "end": f"{end:%H:%M}",
            "place": session.place.name,
        }  # fmt: skip
        url = f"{reverse('administration:activity_calendar_day')}?data={start:%Y-%m-%d}"
        told = {"title": session.activity.title}
        titles = [(person, _("Dones una sessió nova: %(title)s"))]
        if absent:
            titles.append((absent, _("Ja no dones una sessió: %(title)s")))
        for who, title in titles:
            for account in who.accounts.filter(kind="admin"):
                notices.create(account, title % told, text, url)
        if enrolled and session.reinforcement_for_id:
            notify_change(session)
    if not enrolled:
        return
    group = {s.activity_id: s.activity for s, _person in changes if not s.reinforcement_for_id}
    for activity in group.values():
        notify_activity_change(activity)


def send_message(activity, *, by, subject, body, request=None) -> int:
    """AC15: un missatge de l'organitzador a tots els inscrits vius de l'activitat. Queda al
    registre sense el text."""
    permissions.require(by, permissions.MESSAGE, activity, request=request)
    subject, body = (subject or "").strip(), (body or "").strip()
    if not subject or not body:
        raise ValidationError(_("Cal l'assumpte i el text del missatge."))
    if len(subject) > MAX_SUBJECT or len(body) > MAX_BODY:
        raise ValidationError(
            _("L'assumpte té %(s)s caràcters com a màxim i el text, %(b)s.")
            % {"s": MAX_SUBJECT, "b": MAX_BODY}
        )
    context = {"title": activity.title, "subject": subject, "body": body,
               "sender": str(by.person)}  # fmt: skip
    sent = sum(_send(MESSAGE, row.person, context) for row in _rows(activity, Enrolment.LIVE))
    audit.record(MESSAGE_SENT, actor=by, target=activity, details={"emails": sent},
                 request=request)  # fmt: skip
    return sent
