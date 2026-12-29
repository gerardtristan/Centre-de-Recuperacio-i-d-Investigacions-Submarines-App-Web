"""Càrrec del lloguer al participant (T-M03-11 i la part de càrrecs de la T-M03-16; RN-M03-11
[A validar: junta i tresorer, S-M03-03]; CA-M03-13, 14 i 19).

Tot va darrere de l'interruptor `equipment.rental_charges_enabled`, **apagat** (D2: diners que veu
un soci). Apagat, un lloguer no crea cap càrrec i res d'aquí no fa res.

- `charge_for(assignment)`: en confirmar un lloguer amb preu per al participant, un càrrec a part
  de tipus «inscripció» amb aquest preu i el departament i el centre de cost de l'activitat. El
  cobra el 05b com qualsevol càrrec d'inscripció.
  El participant en rep l'avís per la cua (`notify`): amb un compte personal actiu, el correu
  `avis-carrec-lloguer` amb l'enllaç a la pantalla de pagament; sense (un convidat web o del
  taulell), l'enllaç de convidat del càrrec (00).
- `void_for(assignment, reason)`: en cancel·lar l'assignació, s'anul·la el càrrec si és pendent i
  no hi ha cap pagament en curs. D'un de pagat, en surt una proposta de devolució del que queda per
  tornar, a la llista del tresorer (P-531 B, decisió 132; RN-M03-20): una sola per càrrec, i cap
  diner no torna sense ell. Si el pagament en curs acaba entrant, també (`on_charge_paid`); si no
  entra, l'anul·la la cua (`retry_voids`).
- `unpayable(ids)`: el d'un lloguer cancel·lat que encara és pendent no el pot pagar ningú, i el
  tresorer el veu a «Devolucions» (P-1258 A, decisió 132; RN-T19).
- `unpaid(activity)`: els càrrecs de lloguer pendents, motiu per no tancar l'activitat (CA-M03-19).
"""

from collections import Counter

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.accounts.invitations import has_active_personal_account
from apps.activities.cancellation import propose_refund
from apps.activities.deadlines import paying
from apps.core import audit, business_settings, charges, guest_links, mail
from apps.core.models import Charge

from .models import EquipmentAssignment

SWITCH = "equipment.rental_charges_enabled"
ORIGIN = "equipment"
CHARGED = "equipment.rental_charged"
NOTICE_TEMPLATE = "avis-carrec-lloguer"
NOTICE_ACTOR = audit.system("equipment.rental_charges")


def enabled() -> bool:
    return bool(business_settings.get(SWITCH))


@transaction.atomic
def charge_for(assignment, *, by, tell=True) -> Charge | None:
    if (
        not enabled()
        or assignment.origin != EquipmentAssignment.Origin.RENTED
        or not assignment.participant_price_cents
        or assignment.charge_id
    ):
        return None
    activity = assignment.activity
    concept = _("Lloguer de material: %(type)s (%(activity)s)") % {
        "type": assignment.equipment_type.name, "activity": activity.title,
    }  # fmt: skip
    charge = charges.create_charge(
        assignment.enrolment.person,
        kind=Charge.Kind.ENROLMENT,
        amount_cents=assignment.participant_price_cents,
        concept=concept[: Charge._meta.get_field("concept").max_length],
        origin=ORIGIN,
        by=by,
        department=activity.department,
        cost_centre=activity.cost_centre,
    )
    assignment.charge = charge
    assignment.save(update_fields=["charge"])
    audit.record(
        CHARGED, actor=by, target=assignment,
        details={"charge": charge.pk, "amount_cents": charge.amount_cents},
    )  # fmt: skip
    if tell:
        notify([assignment])
    return charge


def notify_all(rented) -> None:
    """Uns quants lloguers alhora (ENC-150 b): un sol avís per participant, amb tots els seus."""
    by_person: dict[int, list] = {}
    for row in rented:
        if row.charge_id:
            by_person.setdefault(row.enrolment.person_id, []).append(row)
    for rows in by_person.values():
        notify(rows)


def notify(rows) -> bool:
    """L'avís dels càrrecs d'un participant en una activitat, a la cua i dins de la mateixa
    transacció. Amb més d'un, l'enllaç va a l'inici del seu espai, on els té tots; sense compte,
    un enllaç de convidat per càrrec, que és el que el deixa pagar (P-1357)."""
    person = rows[0].enrolment.person
    to = mail.recipient_for(person)  # d'un menor de 14 anys, el del representant (ENC-025)
    if not to:
        return False
    if not has_active_personal_account(person):  # el canal no ho diu: el taulell és DESK
        for row in rows:
            guest_links.create(person, row.charge, by=NOTICE_ACTOR)  # envia l'enllaç per pagar-lo
        return True
    one = reverse("payments:charge", args=[rows[0].charge_id])
    names = Counter(row.equipment_type.name for row in rows)
    context = {
        "title": rows[0].activity.title,
        "equipment": ", ".join(name if n == 1 else f"{n} × {name}" for name, n in names.items()),
        "amount": charges.euros(sum(row.charge.amount_cents for row in rows)),
        "link": settings.PUBLIC_SITE_URL + (one if len(rows) == 1 else reverse("core:home")),
    }
    return mail.queue_email(NOTICE_TEMPLATE, to=to, person=person, context=context) is not None


def unpayable(charge_ids) -> set[int]:
    """Els càrrecs d'una assignació cancel·lada (`charges.register_unpayable_check`), si no en
    paguen també una de viva."""
    cancelled = EquipmentAssignment.Status.CANCELLED
    rows = EquipmentAssignment.objects.filter(charge__in=charge_ids)
    alive = rows.exclude(status=cancelled).values("charge")
    rows = rows.filter(status=cancelled).exclude(charge__in=alive)
    return set(rows.values_list("charge_id", flat=True))


@transaction.atomic
def void_for(assignment, reason, *, by) -> bool:
    """El càrrec d'una assignació ja cancel·lada. Diu si l'ha anul·lat."""
    if not unpayable([assignment.charge_id]):  # no en té, o en paga una altra de viva
        return False
    # Bloquejat: si el pagament acaba d'entrar, cal la proposta i no l'anul·lació (ENC-092).
    charge = Charge.objects.select_for_update().get(pk=assignment.charge_id)
    assignment.charge = charge
    if charge.status == Charge.Status.PAID:
        propose_refund(assignment.enrolment, charge, reason)
    if charge.status != Charge.Status.PENDING or paying(charge):
        return False
    charges.cancel(charge, reason, by=by)
    return True


@transaction.atomic
def on_charge_paid(event) -> None:
    """Un pagament que entra quan el lloguer ja és cancel·lat no es queda sense proposta: el que era
    en curs, o la transferència bona que hi casa el tresorer (P-1258 A)."""
    row = (
        EquipmentAssignment.objects.select_for_update(of=("self",))
        .filter(charge=event.payload.get("charge"), status=EquipmentAssignment.Status.CANCELLED)
        .first()
    )
    if row is None or not unpayable([row.charge_id]):
        return
    charge = Charge.objects.select_for_update().get(pk=row.charge_id)
    if charge.status == Charge.Status.PAID:  # si se n'ha desfet la conciliació, no es toca
        propose_refund(row.enrolment, charge, _("Pagat quan el material ja s'havia cancel·lat."))


def retry_voids() -> int:
    """Com `cancellation.retry_pending_voids`: anul·la el càrrec d'un lloguer cancel·lat mentre es
    pagava, quan l'intent ja ha acabat sense pagar. Si ja s'havia pagat i se n'ha desfet el
    pagament, mai: ho decideix el tresorer (P-1258 A). Torna quants n'anul·la."""
    rows = EquipmentAssignment.objects.filter(
        status=EquipmentAssignment.Status.CANCELLED,
        charge__status=Charge.Status.PENDING,
        charge__payments=None,
    )
    reason = _("El material es va cancel·lar mentre es pagava, i el pagament no ha entrat.")
    return sum(void_for(row, reason, by=NOTICE_ACTOR) for row in rows)


def unpaid(activity):
    return EquipmentAssignment.objects.filter(
        activity=activity, charge__status=Charge.Status.PENDING
    ).exclude(status=EquipmentAssignment.Status.CANCELLED)
