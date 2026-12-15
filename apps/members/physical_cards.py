"""Número de carnet i carnet físic (decisió 119, punts 3 a 7; T-DX-227b; RN-M01-25).

Tot va darrere de l'ajust `members.cards.physical_and_number_enabled`, que neix apagat i no
s'encén a producció sense la resposta de la junta (P-999). Apagat, no canvia res.

- **Número de carnet:** número de soci i versió del carnet («504-2»), calculat de
  `MemberCard.version`, sense cap camp nou. La verificació pública no el mostra (RN-M01-26).
- **Carnet físic:** després d'emetre el digital, el soci pot triar «També físic» si l'ajust del
  preu no és 0. Es crea un càrrec del tipus «carnet» amb el servei de càrrecs de la 00, al
  departament de l'ajust (buit: «General»), que es paga com un pagament puntual: mai per
  domiciliació (017 i 058; les remeses només agafen quotes).
- **Comanda:** `on_charge_paid` (subscriptor de `charge.paid`) hi posa la data de pagament, i la
  secretaria, amb P21, la marca com a lliurada; totes dues coses deixen registre.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings
from apps.core import charges as core_charges
from apps.core.models import Charge, Department
from apps.core.permissions import has_perm

from . import cards
from . import settings as member_settings
from .models import PhysicalCardOrder

ORIGIN = "members.card"
ORDERED = "members.card.physical_ordered"
PAID = "members.card.physical_paid"
DELIVERED = "members.card.physical_delivered"
SYSTEM = audit.system("members.card.physical_paid")


def enabled() -> bool:
    return bool(business_settings.get(member_settings.PHYSICAL_CARD_ENABLED))


def card_number(card) -> str | None:
    """«Número de soci-versió», només amb l'interruptor encès (punt 3)."""
    if card is None or not enabled():
        return None
    return f"{card.member.member_number}-{card.version}"


def offer() -> dict | None:
    """El preu i el termini del físic, o `None` si no es pot triar (apagat o preu 0)."""
    if not enabled():
        return None
    price = business_settings.get(member_settings.PHYSICAL_CARD_PRICE)
    if price <= 0:
        return None
    days = business_settings.get(member_settings.PHYSICAL_CARD_DAYS)
    return {"price_cents": price, "price": core_charges.euros(price), "days": days}


def check_department(value) -> None:
    """L'ajust del departament (registrat a `MembersConfig.ready`): buit o un departament actiu."""
    if value and not Department.objects.filter(name=value, active=True).exists():
        raise ValidationError(_("Ha de ser el nom d'un departament actiu."))


def can_order(member) -> bool:
    """`member` ve de `cards.load_member`: hi ha oferta, té un carnet vigent i no l'ha demanat."""
    card = cards.active_card(member)
    return (
        offer() is not None
        and card is not None
        and not PhysicalCardOrder.objects.filter(card=card).exists()
    )


def order(member, *, by, request=None) -> PhysicalCardOrder:
    """«També físic»: el càrrec i la comanda del carnet vigent, tot o res."""
    loaded = cards.load_member(member.pk)
    if not can_order(loaded):
        raise ValidationError(_("Ara no pots demanar el carnet físic."))
    terms = offer()
    card = cards.active_card(loaded)
    name = business_settings.get(member_settings.PHYSICAL_CARD_DEPARTMENT) or Department.GENERAL
    with transaction.atomic():
        charge = core_charges.create_charge(
            loaded.person,
            kind=Charge.Kind.CARD,
            amount_cents=terms["price_cents"],
            concept=_("Carnet físic %(number)s") % {"number": card_number(card)},
            origin=ORIGIN,
            by=by,
            department=Department.objects.get(name=name),
        )
        created = PhysicalCardOrder.objects.create(
            card=card, charge=charge, delivery_days=terms["days"]
        )
        audit.record(ORDERED, actor=by, target=created, request=request)
    return created


@transaction.atomic
def on_charge_paid(event) -> PhysicalCardOrder | None:
    """Subscriptor de `charge.paid`: la comanda del càrrec pagat passa a pagada."""
    payload = event.payload
    if payload.get("origin") != ORIGIN:
        return None
    found = (
        PhysicalCardOrder.objects.select_for_update()
        .filter(charge_id=payload.get("charge"), charge__status=Charge.Status.PAID)
        .first()
    )
    if found is None or found.paid_at is not None:
        return None
    found.paid_at = timezone.now()
    found.save(update_fields=["paid_at"])
    audit.record(PAID, actor=SYSTEM, target=found, field="paid_at", new=found.paid_at.isoformat())
    return found


def to_deliver():
    """Les comandes pagades que encara no s'han lliurat, la més antiga primer (punt 6)."""
    return (
        PhysicalCardOrder.objects.filter(paid_at__isnull=False, delivered_at__isnull=True)
        .select_related("card__member__person", "charge")
        .order_by("paid_at", "pk")
    )


def mark_delivered(found, *, by, request=None) -> PhysicalCardOrder:
    """P21 amb edició. Només una comanda pagada i encara no lliurada."""
    if not has_perm(by, cards.REVOKE_PERMISSION, write=True):
        raise ValidationError(_("No pots marcar comandes de carnet físic."))
    with transaction.atomic():
        locked = PhysicalCardOrder.objects.select_for_update().get(pk=found.pk)
        if locked.paid_at is None or locked.delivered_at is not None:
            raise ValidationError(_("Aquesta comanda no està pagada o ja s'ha lliurat."))
        locked.delivered_at, locked.delivered_by = timezone.now(), by
        locked.save(update_fields=["delivered_at", "delivered_by"])
        audit.record(
            DELIVERED,
            actor=by,
            target=locked,
            field="delivered_at",
            new=locked.delivered_at.isoformat(),
            request=request,
        )
    return locked
