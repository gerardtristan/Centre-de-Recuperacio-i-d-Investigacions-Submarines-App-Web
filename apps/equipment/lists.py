"""Llistes de material (ENC-148; RN-M03-17; MT5). Una llista porta línies obligatòries i opcionals i
pot partir d'una altra: en rep totes les línies i els canvis, i no en pot treure cap (decisió 138).
Cada fitxa del catàleg i cada tipus d'activitat de busseig poden tenir una llista per defecte.

- **Ajuntar llistes** té una sola regla, `merge`: el mateix tipus surt un cop, obligatori si ho és
  en alguna, amb la quantitat més gran. Val per a l'herència i per afegir llistes a una activitat.
- **Arxivar:** una llista arxivada no es pot triar de nou, però qui ja la fa servir la conserva: les
  fitxes, els tipus i les llistes que en parteixen no perden cap línia.
- Cap canvi d'aquí no toca les activitats creades (`typical`)."""

from collections import defaultdict
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import audit
from apps.core.listing import fold

from .access import TYPICAL, require
from .inventory import lock_codes
from .models import EquipmentList, EquipmentListDefault, EquipmentListLine, EquipmentType

CHANGED = "equipment.typical_template_changed"
MAX_QUANTITY = 100  # per participant; la peça `equipment/_llista_material.html` en diu el mateix
NOT_DIVING = gettext_lazy("Aquest tipus no és de busseig: no porta material.")


@dataclass(frozen=True)
class Line:
    """Una línia ja ajuntada. `sources`: de quines llistes ve, la pròpia primer; no compta per
    comparar-la."""

    equipment_type: EquipmentType
    is_required: bool
    quantity_per_participant: int
    sources: tuple = field(default=(), compare=False)


def merge(rows) -> list[Line]:
    """Línies de llistes o d'una activitat, d'un tipus cadascuna, per nom."""
    by_type = defaultdict(list)
    for row in rows:
        by_type[row.equipment_type].append(row)
    lines = [
        Line(
            kind,
            any(row.is_required for row in same),
            max(row.quantity_per_participant for row in same),
            tuple(row.equipment_list for row in same if isinstance(row, EquipmentListLine)),
        )
        for kind, same in by_type.items()
    ]
    return sorted(lines, key=lambda line: line.equipment_type.name)


def chain(pk, bases) -> list[int]:
    """La llista i totes aquelles de què parteix, en ordre. Si hi hagués un cercle, s'atura."""
    steps = []
    while pk is not None and pk not in steps:
        steps.append(pk)
        pk = bases.get(pk)
    return steps


def _bases() -> dict:
    return dict(EquipmentList.objects.values_list("pk", "based_on_id"))


def every_line() -> dict[int, list[Line]]:
    """Les línies de cada llista, amb les que rep, en dues consultes."""
    own = defaultdict(list)
    for line in EquipmentListLine.objects.select_related("equipment_type", "equipment_list"):
        own[line.equipment_list_id].append(line)
    bases = _bases()
    return {pk: merge(row for step in chain(pk, bases) for row in own[step]) for pk in bases}


def effective_lines(equipment_list) -> list[Line]:
    return every_line()[equipment_list.pk]


def owner_of(activity) -> dict:
    if activity.catalogue_entry_id:
        return {"catalogue_entry_id": activity.catalogue_entry_id}
    return {"outing_type_id": activity.outing_type_id}


def default_lines(**owner) -> list[Line]:
    """Les línies de la llista per defecte d'una fitxa o d'un tipus; sense llista, cap."""
    default = EquipmentListDefault.objects.filter(**owner).select_related("equipment_list").first()
    return effective_lines(default.equipment_list) if default else []


def _lock() -> dict:
    """Totes les llistes, amb un sol canvi alhora: el segon ja veu el primer (cap cercle ni cap nom
    repetit entre dues persones)."""
    lock_codes()
    return {row.pk: row for row in EquipmentList.objects.all()}


def _check(name, based_on, lists, keep=None) -> str:
    """El nom, net; `keep`: la llista que es canvia."""
    name = " ".join((name or "").split())
    if not name or len(name) > 150:
        raise ValidationError(_("Cal el nom de la llista (150 caràcters com a màxim)."))
    if any(fold(row.name) == fold(name) for row in lists.values() if row != keep):
        raise ValidationError(_("Ja hi ha una llista que es diu «%(name)s».") % {"name": name})
    if based_on is None or (keep and based_on.pk == keep.based_on_id):
        return name
    if keep and keep.pk in chain(based_on.pk, {pk: row.based_on_id for pk, row in lists.items()}):
        raise ValidationError(
            _("«%(name)s» no pot partir de «%(base)s»: faria un cercle.")
            % {"name": name, "base": based_on.name}
        )
    if not lists[based_on.pk].active:
        raise ValidationError(_("«%(name)s» és arxivada.") % {"name": based_on.name})
    return name


@transaction.atomic
def create_list(name, *, by, based_on=None) -> EquipmentList:
    require(by, TYPICAL)
    name = _check(name, based_on, _lock())
    created = EquipmentList.objects.create(name=name, based_on=based_on)
    details = {"based_on": based_on.name if based_on else ""}
    audit.record(CHANGED, actor=by, target=created, field="name", new=name, details=details)
    return created


@transaction.atomic
def update_list(equipment_list, *, by, name, based_on) -> EquipmentList:
    require(by, TYPICAL)
    lists = _lock()
    locked = lists[equipment_list.pk]
    old = (locked.name, lists.get(locked.based_on_id))
    locked.name, locked.based_on = _check(name, based_on, lists, keep=locked), based_on
    locked.save(update_fields=["name", "based_on"])
    changes = {
        "name": (old[0], locked.name),
        "based_on": tuple(row.name if row else "" for row in (old[1], based_on)),
    }
    audit.record_changes(CHANGED, actor=by, target=locked, changes=changes)
    return locked


@transaction.atomic
def set_active(equipment_list, active, *, by) -> None:
    """Arxivar o recuperar. Qui ja la fa servir la conserva: res no perd cap línia."""
    require(by, TYPICAL)
    locked = _lock()[equipment_list.pk]
    old, locked.active = locked.active, active
    locked.save(update_fields=["active"])
    audit.record_changes(CHANGED, actor=by, target=locked, changes={"active": (old, active)})


def quantity(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_QUANTITY:
        raise ValidationError(
            _("La quantitat per participant és un enter de 0 a %(max)s.") % {"max": MAX_QUANTITY}
        )
    return value


def describe(line) -> str:
    """Una línia al registre: «obligatori × 1»; sense línia, «0»."""
    if line is None:
        return "0"
    kind = "obligatori" if line.is_required else "opcional"
    return f"{kind} × {line.quantity_per_participant}"


@transaction.atomic
def set_line(equipment_list, equipment_type, amount, *, by, is_required=True) -> None:
    """La línia pròpia d'un tipus; amb 0, es treu. El que rep d'una altra llista no es toca aquí."""
    require(by, TYPICAL)
    locked = _lock()[equipment_list.pk]
    lines = EquipmentListLine.objects.filter(equipment_list=locked, equipment_type=equipment_type)
    save_line(lines, amount, is_required, by=by, action=CHANGED, target=locked,
              equipment_list=locked, equipment_type=equipment_type)  # fmt: skip


def save_line(lines, amount, is_required, *, by, action, target, **owner) -> None:
    """Desa o treu l'única línia de `lines` (d'una llista o d'una activitat), amb el registre."""
    amount, line = quantity(amount), lines.first()
    old = describe(line)
    if amount == 0:
        lines.delete()
        new = describe(None)
    else:
        line = line or lines.model(**owner)
        line.quantity_per_participant, line.is_required = amount, is_required
        new = describe(line)
        if new != old:
            line.save()
    if new != old:
        name = owner["equipment_type"].name
        audit.record(action, actor=by, target=target, field=name, old=old, new=new)


@transaction.atomic
def set_default(equipment_list, *, by, catalogue_entry=None, outing_type=None) -> None:
    """La llista que copiaran les activitats noves d'una fitxa o d'un tipus; `None`, cap."""
    require(by, TYPICAL)
    if (catalogue_entry is None) == (outing_type is None):
        raise ValidationError(_("La llista per defecte és d'una fitxa o d'un tipus d'activitat."))
    if equipment_list is not None and outing_type is not None and not outing_type.is_diving:
        raise ValidationError(NOT_DIVING)
    lists = _lock()
    owner = {"catalogue_entry": catalogue_entry, "outing_type": outing_type}
    row = EquipmentListDefault.objects.filter(**owner).first()
    old = lists[row.equipment_list_id] if row else None
    if equipment_list == old:
        return
    if equipment_list is None:
        row.delete()
    else:
        equipment_list = lists[equipment_list.pk]
        if not equipment_list.active:
            raise ValidationError(_("«%(name)s» és arxivada.") % {"name": equipment_list.name})
        row = row or EquipmentListDefault(**owner)
        row.equipment_list = equipment_list
        row.save()
    audit.record(
        CHANGED,
        actor=by,
        target=catalogue_entry or outing_type,
        field="equipment_list",
        old=old.name if old else "",
        new=equipment_list.name if equipment_list else "",
    )
