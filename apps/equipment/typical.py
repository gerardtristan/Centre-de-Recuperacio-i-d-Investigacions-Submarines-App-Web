"""Material típic: plantilles, còpia a l'activitat en crear-la i en duplicar-la (T-M03-06;
RN-M03-17; CA-M03-10). Es connecta al 02 pel `post_save` de l'activitat i pel senyal
`activity_duplicated`; el 03 no escriu mai als models del 02."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.activities import material_cost, states, traits
from apps.activities.models import Activity
from apps.core import audit

from .access import TYPICAL, require
from .models import ActivityTypicalEquipment, TypicalEquipmentTemplate

TEMPLATE_CHANGED = "equipment.typical_template_changed"
ACTIVITY_TYPICAL_CHANGED = "equipment.activity_typical_changed"
NOT_EDITABLE = _("Una activitat feta o cancel·lada no es canvia.")
NOT_DIVING = _("Aquest tipus no és de busseig: no porta material.")


def _owner(activity) -> dict:
    if activity.catalogue_entry_id:
        return {"catalogue_entry_id": activity.catalogue_entry_id}
    return {"outing_type_id": activity.outing_type_id}


def template_lines(activity):
    if not traits.has(activity, "is_diving"):  # RN-M02-70: sense busseig, cap material
        return TypicalEquipmentTemplate.objects.none()
    return (
        TypicalEquipmentTemplate.objects.filter(**_owner(activity))
        .select_related("equipment_type")
        .order_by("equipment_type__name")
    )


def lines_for(activity) -> list[tuple]:
    """(tipus, quantitat per participant), per nom: el de l'activitat o, si encara no en té, la
    plantilla. Sense busseig, cap (RN-M02-70)."""
    if not traits.has(activity, "is_diving"):
        return []
    own = (
        ActivityTypicalEquipment.objects.filter(activity=activity)
        .select_related("equipment_type")
        .order_by("equipment_type__name")
    )
    rows = list(own) or list(template_lines(activity))
    return [(row.equipment_type, row.quantity_per_participant) for row in rows]


def copy_from_template(activity) -> None:
    if ActivityTypicalEquipment.objects.filter(activity=activity).exists():
        return
    ActivityTypicalEquipment.objects.bulk_create(
        ActivityTypicalEquipment(
            activity=activity,
            equipment_type=line.equipment_type,
            quantity_per_participant=line.quantity_per_participant,
        )
        for line in template_lines(activity)
    )


def copy_from_original(original, copy) -> None:
    """En duplicar (026, RN-M02-21), la còpia té el material típic de l'original, no el de la
    plantilla (CA-M03-10). Les assignacions no es copien mai."""
    ActivityTypicalEquipment.objects.filter(activity=copy).delete()
    ActivityTypicalEquipment.objects.bulk_create(
        ActivityTypicalEquipment(
            activity=copy,
            equipment_type=line.equipment_type,
            quantity_per_participant=line.quantity_per_participant,
        )
        for line in ActivityTypicalEquipment.objects.filter(activity=original)
    )


def on_activity_saved(sender, instance, created, raw=False, **kwargs) -> None:
    if created and not raw:
        copy_from_template(instance)


def on_activity_changing(sender, instance, raw=False, update_fields=None, **kwargs) -> None:
    """RN-M02-43: sense llista pròpia, un altre tipus de sortida és una altra plantilla. Abans de
    desar-lo, la base de dades encara té l'anterior. En un curs, la fitxa no canvia mai."""
    if raw or "outing_type" not in (update_fields or ()):
        return
    if lines_for(instance) != lines_for(Activity.objects.get(pk=instance.pk)):
        material_cost.mark_outdated([instance.pk])


def on_activity_duplicated(sender, original, copy, **kwargs) -> None:
    copy_from_original(original, copy)


def _quantity(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
        raise ValidationError(_("La quantitat per participant és un enter de 0 a 100."))
    return value


@transaction.atomic
def set_template_line(equipment_type, quantity, *, by, catalogue_entry=None, outing_type=None):
    """MT5: la quantitat d'un tipus a la plantilla d'una fitxa o d'un tipus de sortida; amb 0, la
    línia es treu. Cada canvi va al registre amb el valor anterior. Les activitats sense llista
    pròpia segueixen la plantilla: el 02 avisa que el seu material ha canviat (P-1072 C)."""
    require(by, TYPICAL)
    if (catalogue_entry is None) == (outing_type is None):
        raise ValidationError(_("La plantilla és d'una fitxa o d'un tipus de sortida."))
    if outing_type is not None and not outing_type.is_diving:
        raise ValidationError(NOT_DIVING)
    quantity = _quantity(quantity)
    owner = {"catalogue_entry": catalogue_entry, "outing_type": outing_type}
    line = (
        TypicalEquipmentTemplate.objects.select_for_update()
        .filter(**owner, equipment_type=equipment_type)
        .first()
    )
    old = line.quantity_per_participant if line else 0
    if quantity == 0:
        if line is not None:
            line.delete()
        line = None
    else:
        line = line or TypicalEquipmentTemplate(**owner, equipment_type=equipment_type)
        line.quantity_per_participant = quantity
        line.save()
    audit.record(
        TEMPLATE_CHANGED,
        actor=by,
        target=catalogue_entry or outing_type,
        field=equipment_type.name,
        old=old,
        new=quantity,
    )
    if quantity != old:
        own = ActivityTypicalEquipment.objects.values("activity")
        followers = Activity.objects.filter(**owner).exclude(pk__in=own)
        material_cost.mark_outdated(followers.values("pk"))
    return line


@transaction.atomic
def set_activity_lines(activity, quantities, *, by) -> None:
    """MT5 sobre l'activitat: les quantitats `{tipus: quantitat}` de la seva llista; amb 0, el tipus
    es treu, i un tipus que no hi surt es queda igual. Si encara no té llista pròpia, primer es
    copia la plantilla. Cada canvi va al registre amb el valor anterior. No toca les necessitats de
    qui ja està inscrit, el cost de material previst ni cap càrrec: si la llista ha canviat, el 02
    n'avisa a la fitxa (`material_cost.mark_outdated`; P-1072 C)."""
    require(by, TYPICAL, activity)
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    if not states.is_editable(locked):
        raise ValidationError(NOT_EDITABLE)
    if not traits.has(locked, "is_diving"):
        raise ValidationError(NOT_DIVING)
    before = lines_for(locked)
    own = ActivityTypicalEquipment.objects.filter(activity=locked)
    template = [(t.equipment_type, t.quantity_per_participant) for t in template_lines(locked)]
    for equipment_type, quantity in [*([] if own.exists() else template), *quantities.items()]:
        _set_activity_line(locked, equipment_type, _quantity(quantity), by)
    if template and not own.exists():  # sense cap línia, `lines_for` tornaria a la plantilla
        raise ValidationError(
            _("Deixa almenys un tipus: sense cap, l'activitat tornaria a seguir la plantilla.")
        )
    if lines_for(locked) != before:
        material_cost.mark_outdated([locked.pk])


def _set_activity_line(activity, equipment_type, quantity, by) -> None:
    line = ActivityTypicalEquipment.objects.filter(
        activity=activity, equipment_type=equipment_type
    ).first()
    old = line.quantity_per_participant if line else 0
    if quantity == old:
        return
    if quantity == 0:
        line.delete()
    else:
        line = line or ActivityTypicalEquipment(activity=activity, equipment_type=equipment_type)
        line.quantity_per_participant = quantity
        line.save()
    audit.record(
        ACTIVITY_TYPICAL_CHANGED,
        actor=by,
        target=activity,
        field=equipment_type.name,
        old=old,
        new=quantity,
    )
