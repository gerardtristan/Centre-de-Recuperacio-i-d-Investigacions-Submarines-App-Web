"""Cost d'ús del material del club per tipus (T-M03-22b; VC-28; RN-M03-08 i RN-AJ-04) i preu d'ús
per al participant (`UsagePrice`; ENC-151; RN-M03-11): de soci i de no soci, per dia (P-1370), amb
els mateixos permisos i versions. No tenir preu no és el mateix que un preu de 0 €.

- Qui el canvia: `settings.edit.equipment.usage_rates` (el tresorer, `core/0071`); qui el veu:
  l'apartat «Material» dels ajustos (`settings.section.equipment`). Sense permís, «no trobat».
- Un canvi és una fila nova de `UsageRate` amb data d'entrada en vigor no anterior a avui i nota:
  les files velles no es toquen i les assignacions ja fetes conserven el cost que van copiar.
- Va al registre (valor anterior i nou) i avisa el tresorer i la junta (`notify_money_change`).
La pantalla és la de l'apartat d'ajustos del 03 (T-M03-22, amb el nucli).
"""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings
from apps.core.charges import euros
from apps.core.permissions import has_perm

from .centres import _cents, _check_version
from .costs import usage_cost_on, usage_costs_on
from .models import EquipmentType, UsagePrice, UsageRate

EDIT = "settings.edit.equipment.usage_rates"  # VC-28
SECTION = "equipment"
CHANGED = "equipment.usage_rate_changed"
PRICE_CHANGED = "equipment.usage_price_changed"


def _per_day(cents: int) -> str:
    return _("%(amount)s per dia") % {"amount": euros(cents)}


def price_on(equipment_type, on) -> UsagePrice | None:
    """El preu d'ús vigent en una data. `None`: no en té, o el tenia i s'ha tret."""
    last = (
        UsagePrice.objects.filter(equipment_type=equipment_type, valid_from__lte=on)
        .order_by("-valid_from")
        .first()
    )
    return last if last and last.member_price_cents is not None else None


def _upcoming(model, kind, today):
    rows = model.objects.filter(equipment_type=kind, valid_from__gt=today)
    return rows.order_by("valid_from").first()


def rates(*, viewer, today=None) -> list[dict]:
    """Per tipus actiu: el cost i el preu vigents avui i el canvi previst més proper de cada un."""
    if not business_settings.can_view(viewer, SECTION):
        raise Http404
    today = today or timezone.localdate()
    rows, kinds = [], list(EquipmentType.objects.filter(active=True).order_by("name"))
    costs = usage_costs_on(kinds, today)
    for kind in kinds:
        rows.append({
            "type": kind,
            "cents": costs.get(kind.pk),  # `None`: ningú no n'ha posat cap
            "upcoming": _upcoming(UsageRate, kind, today),
            "price": price_on(kind, today),
            "upcoming_price": _upcoming(UsagePrice, kind, today),
        })  # fmt: skip
    return rows


@transaction.atomic
def set_rate(equipment_type, *, cost_per_day_cents, valid_from, note, by, today=None) -> UsageRate:
    if not has_perm(by, EDIT, write=True):
        raise Http404
    today = today or timezone.localdate()
    note = _check_version(valid_from, note, today)
    cents = _cents(cost_per_day_cents)
    previous = usage_cost_on(equipment_type, valid_from)
    try:
        with transaction.atomic():
            rate = UsageRate.objects.create(
                equipment_type=equipment_type, cost_per_day_cents=cents, valid_from=valid_from
            )
    except IntegrityError as error:
        raise ValidationError(
            _("Aquest tipus ja té un cost d'ús que comença aquell dia.")
        ) from error
    audit.record(
        CHANGED, actor=by, target=rate, field="cost_per_day_cents", old=previous, new=cents,
        reason=note, details={"type": equipment_type.name, "valid_from": str(valid_from)},
    )  # fmt: skip
    business_settings.notify_money_change(
        what=_("Cost d'ús: %(type)s") % {"type": equipment_type.name},
        previous=_per_day(previous), new=_per_day(cents), changed_by=by, note=note,
        effective_from=valid_from,
    )  # fmt: skip
    return rate


def _show(price) -> str:
    if price is None or price.member_price_cents is None:
        return _("sense preu")
    return _("%(member)s de soci / %(general)s de no soci, per dia") % {
        "member": euros(price.member_price_cents), "general": euros(price.non_member_price_cents),
    }  # fmt: skip


@transaction.atomic
def set_price(
    equipment_type, *, member_price_cents, non_member_price_cents, valid_from, note, by, today=None
) -> UsagePrice:
    """Una versió nova del preu d'ús. Amb els dos preus a `None`, el tipus deixa de tenir-ne."""
    if not has_perm(by, EDIT, write=True):
        raise Http404
    note = _check_version(valid_from, note, today or timezone.localdate())
    new = {
        "member_price_cents": _cents(member_price_cents, optional=True),
        "non_member_price_cents": _cents(non_member_price_cents, optional=True),
    }
    if (new["member_price_cents"] is None) != (new["non_member_price_cents"] is None):
        raise ValidationError(_("Calen els dos preus: el de soci i el de no soci."))
    previous = price_on(equipment_type, valid_from)
    if previous is None and new["member_price_cents"] is None:
        raise ValidationError(_("Aquest tipus no té cap preu aquell dia: no hi ha res a treure."))
    try:
        with transaction.atomic():
            price = UsagePrice.objects.create(
                equipment_type=equipment_type, valid_from=valid_from, **new
            )
    except IntegrityError as error:
        raise ValidationError(
            _("Aquest tipus ja té un preu d'ús que comença aquell dia.")
        ) from error
    for name, value in new.items():
        audit.record(
            PRICE_CHANGED, actor=by, target=price, field=name, old=getattr(previous, name, None),
            new=value, reason=note,
            details={"type": equipment_type.name, "valid_from": str(valid_from)},
        )  # fmt: skip
    business_settings.notify_money_change(
        what=_("Preu d'ús per al participant: %(type)s") % {"type": equipment_type.name},
        previous=_show(previous), new=_show(price), changed_by=by, note=note,
        effective_from=valid_from,
    )  # fmt: skip
    return price
