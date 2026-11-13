"""Avisos del 02 als participants, per correu (T-M02-21; RN-M02-18 i RN-M02-19; CA-M02-20).

Cada funció posa un correu a la cua de la 00 (`mail.queue_email`), dins la mateixa transacció que
el canvi que l'origina: si el canvi es desfà, el correu no surt.

- **A qui.** A l'adreça del compte personal actiu de la persona; si no en té, al seu correu de
  contacte. Sense cap adreça, no s'envia res (no és un error: una inscripció presencial pot no
  tenir correu).
- **Què porta.** Dades de l'activitat i de la mateixa inscripció. Mai dades d'altres persones, ni
  de salut, ni de la llicència. L'enllaç de pagament d'un convidat no surt d'aquí: l'envia la 00
  (`guest_links`), que és l'única que coneix el testimoni.
- **Textos provisionals** [A validar: junta i secretaria]: les plantilles són a
  `templates/emails/` i es poden canviar sense tocar el codi.

**Fora d'aquesta peça:** l'avís a la safata de l'app (RN-M02-19): la safata d'avisos de la 00
(`notices.post`) no existeix (P-77). El fitxer del calendari no va adjunt (RN-A12: cap adjunt):
qui té compte el baixa de «Les meves activitats».
"""

from django.conf import settings
from django.urls import reverse

from apps.accounts.models import Account
from apps.core import mail
from apps.core.charges import euros

from .models import Enrolment

S = Enrolment.Status

ENROLLED_PENDING = "inscripcio-pendent"
ENROLLED_WAITING = "inscripcio-espera"
CONFIRMED = "inscripcio-confirmada"
OFFERED = "placa-oferta"
EXPIRED = "inscripcio-caducada"
HAS_ACCOUNT = "inscripcio-amb-compte"
ENROLMENT_CANCELLED = "inscripcio-cancellada"
ACTIVITY_CANCELLED = "activitat-cancellada"
ACTIVITY_CHANGED = "canvi-activitat"
REMINDER = "recordatori-activitat"
MESSAGE = "missatge-activitat"
REINFORCEMENT = "reforc-confirmat"
CERTIFICATE = "certificat-emes"

UNPAID = "unpaid"
OFFER_LAPSED = "offer"


def personal_account(person) -> Account | None:
    return Account.objects.filter(
        person=person, kind=Account.Kind.PERSONAL, status=Account.Status.ACTIVE
    ).first()


def address_for(person) -> str:
    """On s'escriu a una persona: el correu del seu compte personal o, si no en té, el de
    contacte. Buit si no en té cap."""
    account = personal_account(person)
    if account is not None:
        return account.login
    return person.contact_email or ""


def _url(name, *args) -> str:
    return settings.PUBLIC_SITE_URL + reverse(name, args=args)


def _context(enrolment) -> dict:
    activity = enrolment.activity
    has_account = personal_account(enrolment.person) is not None
    return {
        "title": activity.title,
        "starts_on": activity.starts_on,
        "ends_on": activity.ends_on,
        "location": activity.location,
        "meeting_point": activity.meeting_point,
        "free": enrolment.price_cents == 0,
        "amount": euros(enrolment.price_cents),
        # Qui té compte ho veu tot a «Les meves activitats»; un convidat no hi pot entrar.
        "my_url": _url("activities:my_detail", enrolment.pk) if has_account else "",
    }


def _send(template, person, context):
    address = address_for(person)
    if not address:
        return None
    return mail.queue_email(template, to=address, person=person, context=context)


def enrolled(enrolment):
    """Just després d'inscriure's: pendent de pagament, a la llista d'espera o confirmada."""
    context = _context(enrolment)
    if enrolment.status == S.WAITLISTED:
        context["position"] = enrolment.waitlist_position
        return _send(ENROLLED_WAITING, enrolment.person, context)
    if enrolment.status == S.CONFIRMED:
        return confirmed(enrolment)
    context["due_at"] = enrolment.payment_due_at
    return _send(ENROLLED_PENDING, enrolment.person, context)


def confirmed(enrolment):
    return _send(CONFIRMED, enrolment.person, _context(enrolment))


def offered(enrolment):
    context = _context(enrolment)
    context["expires_at"] = enrolment.offer_expires_at
    return _send(OFFERED, enrolment.person, context)


def expired(enrolment, why):
    context = _context(enrolment)
    context["unpaid"] = why == UNPAID
    return _send(EXPIRED, enrolment.person, context)


def has_account(person, activity):
    """Algú ha fet servir el formulari de convidat amb el correu d'un compte personal: se li diu
    que hi entri. No es crea cap inscripció."""
    context = {
        "title": activity.title,
        "enrol_url": _url("activities:enrol", activity.pk),
    }
    return _send(HAS_ACCOUNT, person, context)


def enrolment_cancelled(enrolment, *, by_club, refund):
    """La inscripció s'ha cancel·lat: pel participant mateix o pel club (amb el motiu)."""
    context = _context(enrolment)
    context.update(
        by_club=by_club,
        reason=enrolment.cancelled_reason if by_club else "",
        refund=refund,
    )
    return _send(ENROLMENT_CANCELLED, enrolment.person, context)


def activity_cancelled(enrolment, *, reason, refund):
    """El club ha cancel·lat l'activitat: ho sap tothom que hi tenia una inscripció viva, també
    qui era a la llista d'espera (P-M02-D pas 4)."""
    context = _context(enrolment)
    context.update(reason=reason, refund=refund)
    return _send(ACTIVITY_CANCELLED, enrolment.person, context)


def reinforcement_confirmed(proposal, sessions):
    """El reforç s'ha confirmat: dates i preu (P-M02-F pas 4)."""
    enrolment = proposal.enrolment
    context = _context(enrolment)
    context.update(
        sessions=[
            {"starts_at": s.starts_at, "location": s.location or enrolment.activity.location}
            for s in sessions
        ],
        free=not proposal.price_cents,
        amount=euros(proposal.price_cents or 0),
    )
    return _send(REINFORCEMENT, enrolment.person, context)


def certificate_issued(enrolment):
    return _send(CERTIFICATE, enrolment.person, _context(enrolment))


# --- Canvis, recordatoris i missatge (RN-M02-18 i RN-M02-19) --------------------------------------

NOTIFY_CHANGES = ("open", "registration_closed", "in_progress")


def activity_changed(activity, what) -> int:
    """Ha canviat el programa, una sessió, el lloc o l'hora d'una activitat publicada: ho saben
    tots els inscrits vius amb plaça (confirmats, pendents de pagament i amb una plaça oferta;
    RN-M02-18; CA-M02-20). Torna a quants s'ha escrit. En un esborrany no avisa ningú."""
    if activity.status not in NOTIFY_CHANGES:
        return 0
    sent = 0
    rows = Enrolment.objects.filter(
        activity=activity, status__in=(S.CONFIRMED, S.PENDING_PAYMENT, S.OFFERED)
    ).select_related("person", "activity")
    for row in rows:
        context = _context(row)
        context["what"] = str(what)
        if _send(ACTIVITY_CHANGED, row.person, context):
            sent += 1
    return sent


def reminder(enrolment, *, when, location):
    """Recordatori d'una sessió (`when`) o d'una sortida (sense hora)."""
    context = _context(enrolment)
    context.update(when=when, where=location or enrolment.activity.location)
    return _send(REMINDER, enrolment.person, context)


def message(enrolment, *, text):
    """Un missatge del responsable als inscrits (AC15)."""
    context = _context(enrolment)
    context["text"] = text
    return _send(MESSAGE, enrolment.person, context)
