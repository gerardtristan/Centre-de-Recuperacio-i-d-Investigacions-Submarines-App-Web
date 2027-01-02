"""Inventari de peces: alta, dades, estats, baixa i historial (T-M03-03; RN-M03-04 i 05). Cap
altra app escriu aquests models. Tot amb MT3 (T-M03-18)."""

import datetime
import re

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.models import Exists, OuterRef
from django.utils.translation import gettext_lazy as _

from apps.core import audit
from apps.core.listing import matches
from apps.core.models import AuditEntry

from .access import INVENTORY, allowed, require
from .measures import clean_measure
from .models import EquipmentAssignment, EquipmentItem, EquipmentReview

ITEM_CREATED = "equipment.item_created"
ITEM_CHANGED = "equipment.item_changed"
ITEM_STATUS = "equipment.item_status_changed"
EDITABLE = ("size", "litres", "purchased_on", "purchase_cost_cents", "next_review_on", "notes")
S = EquipmentItem.Status
# RN-M03-04: disponible ⇄ en revisió; disponible → baixa; en revisió → baixa.
TRANSITIONS = {S.AVAILABLE: {S.IN_REVIEW, S.RETIRED}, S.IN_REVIEW: {S.AVAILABLE, S.RETIRED}}
# El format dels codis és codi (VC-30): MAT-0001, MAT-0002…
CODE = re.compile(r"^MAT-(\d+)$", re.IGNORECASE)
MAX_DIGITS = 6  # d'un codi MAT escrit a mà: un de més llarg deixaria la numeració sense lloc


def with_use(items):
    """Cada peça amb `in_use`: lliurada i encara no retornada (RN-M03-02 i 16; decisió 132)."""
    out = EquipmentAssignment.objects.filter(
        item=OuterRef("pk"), status=EquipmentAssignment.Status.DELIVERED
    )
    return items.annotate(in_use=Exists(out))


def listed(text=""):
    """Les peces de l'inventari, pel codi o el tipus: el llistat i la cerca global (ENC-153)."""
    items = with_use(EquipmentItem.objects.select_related("type"))
    return items.filter(matches(text, "code", "type__name")) if text else items


def in_review_count(account) -> int:
    """Cua de feina de l'Inici (MAN-91): les files de l'inventari amb l'estat «en revisió». Sense
    permís d'edició de l'inventari, 0."""
    return listed().filter(status=S.IN_REVIEW).count() if allowed(account, INVENTORY) else 0


def lock_codes() -> None:
    """Fins al final de la transacció, ningú més no posa cap codi (alta a mà o càrrega)."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ["equipment.codes"])


def next_codes(count: int, *, reserved=()) -> list[str]:
    """Els codis següents, després dels de l'inventari i dels de `reserved` que serien vàlids."""
    codes = EquipmentItem.objects.filter(code__istartswith="MAT-").values_list("code", flat=True)
    numbers = [match.group(1) for code in codes if (match := CODE.match(code))]
    file_numbers = [match.group(1) for code in reserved if (match := CODE.match(code))]
    numbers += [digits for digits in file_numbers if len(digits) <= MAX_DIGITS]
    last = max(map(int, numbers), default=0)
    return [f"MAT-{number:04d}" for number in range(last + 1, last + 1 + count)]


def next_code() -> str:
    return next_codes(1)[0]


def _check(item) -> None:
    item.size, item.litres = clean_measure(item.type, item.size, item.litres)
    if item.type.requires_review and not isinstance(item.next_review_on, datetime.date):
        raise ValidationError(
            _("Falta la data de la propera revisió: aquest tipus de material la necessita.")
        )
    cost = item.purchase_cost_cents
    if cost is not None and (isinstance(cost, bool) or not isinstance(cost, int) or cost < 0):
        raise ValidationError(_("El cost de compra és un enter de cèntims, zero o més."))
    item.notes = (item.notes or "").strip()


def _audit_value(value):
    if isinstance(value, datetime.date):
        return value.isoformat()
    return str(value) if value is not None and not isinstance(value, (int, str)) else value


def new_item(equipment_type, code="", **fields) -> EquipmentItem:
    """Una peça validada i sense desar; el codi pot ser buit (l'alta o la càrrega l'hi posen)."""
    unknown = set(fields) - set(EDITABLE)
    if unknown:
        raise TypeError(f"Camps desconeguts: {sorted(unknown)}")
    if not equipment_type.active:
        raise ValidationError(_("Aquest tipus de material està desactivat."))
    code = (code or "").strip()
    if len(code) > 20:
        raise ValidationError(_("El codi té 20 caràcters com a màxim."))
    if (match := CODE.match(code)) and len(match.group(1)) > MAX_DIGITS:
        raise ValidationError(_("Un codi MAT porta sis xifres com a màxim."))
    item = EquipmentItem(code=code, type=equipment_type, **fields)
    _check(item)
    return item


@transaction.atomic
def create_item(*, equipment_type, by, code="", **fields) -> EquipmentItem:
    """Alta d'una peça. Sense codi, el següent `MAT-NNNN`."""
    require(by, INVENTORY)
    item = new_item(equipment_type, code, **fields)
    lock_codes()
    if not item.code:
        item.code = next_code()
    elif EquipmentItem.objects.filter(code__iexact=item.code).exists():
        raise ValidationError(_("Ja hi ha una peça amb aquest codi."))
    try:
        with transaction.atomic():
            item.save()
    except IntegrityError as error:
        raise ValidationError(_("Ja hi ha una peça amb aquest codi.")) from error
    audit.record(ITEM_CREATED, actor=by, target=item, details={"type": equipment_type.name})
    return item


def load_items(items, *, batch, by, reserved=()) -> None:
    """Les peces d'una càrrega (`imports.confirm`): validades amb `new_item` i amb els codis
    bloquejats. Els automàtics venen després de tots els del fitxer (`reserved`), també els de les
    files excloses: si en prenguessin un, la fila corregida ja no podria entrar."""
    coded = [item for item in items if item.code]
    blank = [item for item in items if not item.code]
    for item in items:
        item.import_batch = batch
    EquipmentItem.objects.bulk_create(coded)
    for item, code in zip(blank, next_codes(len(blank), reserved=reserved), strict=True):
        item.code = code
    EquipmentItem.objects.bulk_create(blank)
    for item in items:
        details = {"type": item.type.name, "batch": batch.pk}
        audit.record(ITEM_CREATED, actor=by, target=item, details=details)


def unload_items(batch) -> int:
    """Esborra les peces d'una càrrega (`imports.undo`) i en torna el nombre. Si alguna ja s'ha
    assignat, revisat o canviat, no n'esborra cap. Les bloqueja abans de mirar-ho: una assignació
    a mitges acaba primer i es veu, i una de nova ja no troba la peça."""
    items = EquipmentItem.objects.select_for_update().filter(import_batch=batch).order_by("pk")
    codes = {item.pk: item.code for item in items}
    changed = AuditEntry.objects.filter(
        action__in=(ITEM_CHANGED, ITEM_STATUS),
        target_type=EquipmentItem._meta.label_lower,
        target_id__in=[str(pk) for pk in codes],
    )
    touched = {int(pk) for pk in changed.values_list("target_id", flat=True)}
    for related in (EquipmentAssignment, EquipmentReview):
        touched |= set(related.objects.filter(item__in=codes).values_list("item_id", flat=True))
    if touched:
        raise ValidationError(
            _("Aquestes peces ja s'han assignat, revisat o canviat: %(codes)s.")
            % {"codes": ", ".join(codes[pk] for pk in sorted(touched))}
        )
    EquipmentItem.objects.filter(pk__in=codes).delete()
    return len(codes)


def lock_item(pk) -> EquipmentItem:
    """La peça, bloquejada fins al final de la transacció; el seu tipus, no."""
    items = EquipmentItem.objects.select_for_update(of=("self",)).select_related("type")
    item = items.filter(pk=pk).first()
    if item is None:
        raise ValidationError(_("Aquesta peça ja no hi és: s'ha desfet la càrrega que la portava."))
    return item


def unusable(item, last_day) -> str:
    """RN-M03-03: per què una peça no es pot assignar ni lliurar per fer-la servir fins a
    `last_day`; buit, si es pot. Tant és si la baixa ve d'una revisió fallida, de la fitxa o d'una
    pèrdua."""
    if item.status == S.RETIRED:
        return str(_("peça donada de baixa"))
    if item.status == S.IN_REVIEW:
        return str(_("peça en revisió"))
    if item.next_review_on is not None and item.next_review_on < last_day:
        return str(_("revisió vençuda abans de l'últim dia"))
    return ""


@transaction.atomic
def update_item(item, *, by, **changes) -> EquipmentItem:
    """Les dades d'una peça (el codi i el tipus no canvien). Una peça donada de baixa no es toca."""
    require(by, INVENTORY)
    unknown = set(changes) - set(EDITABLE)
    if unknown:
        raise TypeError(f"Camps desconeguts: {sorted(unknown)}")
    item = lock_item(item.pk)
    if item.status == S.RETIRED:
        raise ValidationError(_("Una peça donada de baixa no es modifica."))
    before = {name: _audit_value(getattr(item, name)) for name in changes}
    for name, value in changes.items():
        setattr(item, name, value)
    _check(item)
    item.save()
    audit.record_changes(
        ITEM_CHANGED,
        actor=by,
        target=item,
        changes={name: (before[name], _audit_value(getattr(item, name))) for name in changes},
    )
    return item


@transaction.atomic
def change_status(item, to_status, *, by, reason="") -> EquipmentItem:
    """RN-M03-04. Donar de baixa porta el motiu; una peça donada de baixa no torna."""
    require(by, INVENTORY)
    item = lock_item(item.pk)
    return _set_status(item, to_status, by=by, reason=reason)


def _set_status(item, to_status, *, by, reason="") -> EquipmentItem:
    """El canvi d'estat, amb la peça ja bloquejada (també el fan servir les revisions)."""
    reason = (reason or "").strip()
    if to_status not in TRANSITIONS.get(item.status, ()):
        raise ValidationError(_("Aquest canvi d'estat no és permès."))
    if to_status == S.RETIRED:
        if not reason:
            raise ValidationError(_("Per donar de baixa una peça cal escriure'n el motiu."))
        item.retired_reason = reason
    old = item.status
    item.status = to_status
    item.save()
    audit.record(
        ITEM_STATUS, actor=by, target=item, field="status", old=old, new=to_status, reason=reason
    )
    return item


def history(item):
    """L'historial d'una peça: les entrades del registre d'activitat, de la més antiga."""
    return AuditEntry.objects.filter(
        target_type=EquipmentItem._meta.label_lower, target_id=str(item.pk)
    ).order_by("pk")
