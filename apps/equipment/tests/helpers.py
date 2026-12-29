"""Ajudes de les proves del material. Només dades inventades."""

from apps.equipment.models import (
    EquipmentList,
    EquipmentListDefault,
    EquipmentListLine,
    EquipmentType,
)


def default_line(name, quantity=1, *, required=True, **owner) -> EquipmentListLine:
    """Una línia a la llista per defecte d'una fitxa (`catalogue_entry`) o d'un tipus
    (`outing_type`); si encara no en té, o és «Busseig», se'n fa una. Amb zero, es treu."""
    default = EquipmentListDefault.objects.filter(**owner).first()
    if default is None or default.equipment_list.name == "Busseig":
        (who,) = owner.values()
        created = EquipmentList.objects.create(name=f"Llista de {who} (inventada)")
        default, _new = EquipmentListDefault.objects.update_or_create(
            defaults={"equipment_list": created}, **owner
        )
    kind = EquipmentType.objects.get(name=name)
    lines = EquipmentListLine.objects.filter(
        equipment_list=default.equipment_list, equipment_type=kind
    )
    lines.delete()
    if quantity:
        return EquipmentListLine.objects.create(
            equipment_list=default.equipment_list, equipment_type=kind, is_required=required,
            quantity_per_participant=quantity,
        )  # fmt: skip
