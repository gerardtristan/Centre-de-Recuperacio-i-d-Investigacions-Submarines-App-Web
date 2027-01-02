"""Càrrec del material, llogat o del club, al participant (T-M03-11, ENC-151 i la part de
càrrecs de la T-M03-16; RN-M03-11 [A validar: junta i tresorer, S-M03-03]; CA-M03-13, 14 i 19).

Tot va darrere de l'interruptor `equipment.rental_charges_enabled`, **apagat** (D2: diners que veu
un soci). Apagat, no es crea cap càrrec i res d'aquí no fa res. El del material del club
(ENC-151) segueix el mateix camí, també en cancel·lar-lo.

- `charge_for(assignment)`: en confirmar un lloguer, o en assignar una peça del club, amb preu per
  al participant (en un curs, la del club mai: `club_included`, P-1371), un càrrec a part de tipus
  «inscripció» amb aquest preu i el departament i el centre de cost de l'activitat. El cobra el
  05b com qualsevol càrrec d'inscripció. El participant en rep l'avís per la cua (`notify`):
  amb un compte personal actiu, el correu
  `avis-carrec-lloguer` amb l'enllaç a la pantalla de pagament; sense (un convidat web o del
  taulell), l'enllaç de convidat del càrrec (00) o, amb més d'un, un sol correu
  `avis-carrecs-convidat` amb l'enllaç de cadascun (P-1357).
- `void_for(assignment, reason)`: en cancel·lar l'assignació, s'anul·la el càrrec si és pendent i
  no hi ha cap pagament en curs. D'un de pagat, en surt una proposta de devolució del que queda per
  tornar, a la llista del tresorer (P-531 B, decisió 132; RN-M03-20): una sola per càrrec, i cap
  diner no torna sense ell. Si el pagament en curs acaba entrant, també (`on_charge_paid`); si no
  entra, l'anul·la la cua (`retry_voids`).
  Una peça del club que no s'ha fet servir segueix el mateix camí (P-1390; `RELEASED`).
- `unpayable(ids)`: el d'un lloguer cancel·lat que encara és pendent no el pot pagar ningú, i el
  tresorer el veu a «Devolucions» (P-1258 A, decisió 132; RN-T19).
- `left_by_ended()`: els pendents d'un material ja lliurat d'una inscripció cancel·lada. Es poden
  pagar, i el tresorer els pot anul·lar a «Devolucions» (P-1396; RN-M03-20).
- `unpaid(activity, origin)`: els càrrecs pendents, motiu per no tancar l'activitat (CA-M03-19).
"""

from collections import Counter

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.accounts.invitations import has_active_personal_account
from apps.activities import batches
from apps.activities.cancellation import propose_refund
from apps.activities.deadlines import paying
from apps.activities.models import Activity, Enrolment
from apps.core import audit, business_settings, charges, guest_links, mail
from apps.core.models import Charge

from .models import EquipmentAssignment

SWITCH = "equipment.rental_charges_enabled"
ORIGIN = "equipment"
CHARGED = "equipment.rental_charged"
NOTICE_TEMPLATE = "avis-carrec-lloguer"
GUEST_TEMPLATE = "avis-carrecs-convidat"
NOTICE_ACTOR = audit.system("equipment.rental_charges")
S = EquipmentAssignment.Status
# Les que ja no es paguen: les cancel·lades i les peces del club que no s'han fet servir (P-1390).
RELEASED = Q(status=S.CANCELLED) | Q(status=S.NOT_USED, origin=EquipmentAssignment.Origin.CLUB)


def club_included(activity) -> bool:
    """P-1371 (RN-M03-11): als cursos, el material del club ja va inclòs al preu del curs."""
    return activity.kind == Activity.Kind.COURSE


def enabled() -> bool:
    return bool(business_settings.get(SWITCH))


@transaction.atomic
def charge_for(assignment, *, by, tell=True) -> Charge | None:
    # Ni sense preu ni amb un preu de zero no hi ha càrrec; el propi no té mai preu.
    if not enabled() or not assignment.participant_price_cents or assignment.charge_id:
        return None
    activity = assignment.activity
    concept = _("Lloguer de material: %(type)s (%(activity)s)")
    if assignment.origin == EquipmentAssignment.Origin.CLUB:
        if club_included(activity):
            return None
        concept = _("Material del club: %(type)s (%(activity)s)")
    concept %= {"type": assignment.equipment_type.name, "activity": activity.title}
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


def set_amount(assignment, cents, *, by) -> None:
    """Un preu nou en un càrrec pendent (ENC-151 b); amb 0 €, el càrrec s'anul·la i l'assignació
    es queda sense. El motiu escrit és al registre de l'assignació."""
    if cents:
        reason = _("Canvi del preu del material.")
        assignment.charge = charges.change_amount(assignment.charge, cents, by=by, reason=reason)
        return
    charges.cancel(assignment.charge, _("El material passa a ser gratuït."), by=by)
    assignment.charge = None
    assignment.save(update_fields=["charge"])


def notify_all(charged) -> None:
    """Unes quantes assignacions alhora (ENC-150 b): un sol avís per participant."""
    by_person: dict[int, list] = {}
    for row in charged:
        if row.charge_id:
            by_person.setdefault(row.enrolment.person_id, []).append(row)
    for rows in by_person.values():
        notify(rows)


def notify(rows) -> bool:
    """L'avís dels càrrecs d'un participant en una activitat, a la cua i dins de la mateixa
    transacció. Amb més d'un, l'enllaç va a l'inici del seu espai, on els té tots; sense compte,
    un sol correu amb l'enllaç de convidat de cada càrrec, que és el que el deixa pagar (P-1357)."""
    person = rows[0].enrolment.person
    to = mail.recipient_for(person)  # d'un menor de 14 anys, el del representant (ENC-025)
    if not to:
        return False
    names = Counter(row.equipment_type.name for row in rows)
    context = {
        "title": rows[0].activity.title,
        "equipment": ", ".join(name if n == 1 else f"{n} × {name}" for name, n in names.items()),
        "amount": charges.euros(sum(row.charge.amount_cents for row in rows)),
    }
    if not has_active_personal_account(person):  # el canal no ho diu: el taulell és DESK
        due = [row.charge for row in rows]
        guest_links.create_many(
            person, due, by=NOTICE_ACTOR, template=GUEST_TEMPLATE, context=context
        )
        return True
    one = reverse("payments:charge", args=[rows[0].charge_id])
    context["link"] = settings.PUBLIC_SITE_URL + (one if len(rows) == 1 else reverse("core:home"))
    return mail.queue_email(NOTICE_TEMPLATE, to=to, person=person, context=context) is not None


def unpayable(charge_ids) -> set[int]:
    """Els càrrecs d'una assignació de `RELEASED` (`charges.register_unpayable_check`), si no en
    paguen també una altra."""
    rows = EquipmentAssignment.objects.filter(charge__in=charge_ids)
    alive = rows.exclude(RELEASED).values("charge")
    rows = rows.filter(RELEASED).exclude(charge__in=alive)
    return set(rows.values_list("charge_id", flat=True))


@transaction.atomic
def void_for(assignment, reason, *, by) -> bool:
    """El càrrec d'una assignació que ja no es paga (`RELEASED`). Diu si l'ha anul·lat."""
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
        .filter(RELEASED, charge=event.payload.get("charge"))
        .first()
    )
    if row is None or not unpayable([row.charge_id]):
        return
    charge = Charge.objects.select_for_update().get(pk=row.charge_id)
    if charge.status == Charge.Status.PAID:  # si se n'ha desfet la conciliació, no es toca
        reason = _("Pagat quan el material ja s'havia cancel·lat.")
        if row.status == S.NOT_USED:
            reason = _("Pagat quan ja se sabia que el material no s'havia fet servir.")
        propose_refund(row.enrolment, charge, reason)


def retry_voids() -> int:
    """Com `cancellation.retry_pending_voids`: anul·la el càrrec d'un lloguer cancel·lat mentre es
    pagava, quan l'intent ja ha acabat sense pagar. Si ja s'havia pagat i se n'ha desfet el
    pagament, mai: ho decideix el tresorer (P-1258 A). Cada un per separat: l'error d'un no atura
    els altres (MAN-92). Torna quants n'anul·la."""
    rows = EquipmentAssignment.objects.filter(
        RELEASED, charge__status=Charge.Status.PENDING, charge__payments=None
    ).in_bulk()
    reason = _("El material ja no s'havia de cobrar i el pagament en curs no ha entrat.")
    return sum(
        batches.one_by_one(
            rows,
            lambda pk: void_for(rows[pk], reason, by=NOTICE_ACTOR),
            "Càrrec pendent d'anul·lar del lloguer",
        )
    )


def left_by_ended(charge_ids=None):
    """P-1396 D (RN-M03-20): el material ja s'havia lliurat quan es va cancel·lar la inscripció.
    `charge_ids`: només entre aquests. El tancament hi passa els de l'activitat; sense, cada
    tancament recorria el material de tot el club."""
    rows = EquipmentAssignment.objects.filter(charge__status=Charge.Status.PENDING)
    if charge_ids is not None:
        rows = rows.filter(charge__in=charge_ids)
    ended = Q(enrolment__status__in=Enrolment.ENDED, status__in=(S.DELIVERED, S.RETURNED))
    others = rows.exclude(ended).exclude(RELEASED).values("charge")  # mai d'una de viva
    return Charge.objects.filter(
        pk__in=rows.filter(ended).exclude(charge__in=others).values("charge")
    )


def unpaid(activity, origin):
    return EquipmentAssignment.objects.filter(
        activity=activity, origin=origin, charge__status=Charge.Status.PENDING
    ).exclude(status=EquipmentAssignment.Status.CANCELLED)
