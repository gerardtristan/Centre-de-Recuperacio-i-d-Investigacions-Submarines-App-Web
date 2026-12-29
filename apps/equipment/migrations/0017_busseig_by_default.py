"""ENC-148 (P-1348 B, decisió 139): «Busseig» és la llista per defecte dels tipus d'activitat que
són de busseig (`OutingType.is_diving`) i no en tenen cap. No toca cap llista triada, cap fitxa del
catàleg ni cap activitat. Si «Busseig» no hi és o és arxivada, no fa res.

El que algú ha decidit a la pantalla és al registre d'activitat, també «cap llista» o, abans de la
0016, cap material; no es toca ni endavant ni enrere. En desfer-la, la llista es busca pel nom: si
algú ha reanomenat «Busseig», es queda on és."""

from django.db import migrations
from django.db.models import CharField
from django.db.models.functions import Cast

BUSSEIG = "Busseig"


def _untouched(apps):
    """Els tipus que ningú ha tocat a «Llistes de material»."""
    decided = apps.get_model("core", "AuditEntry").objects.filter(
        action="equipment.typical_template_changed",
        target_type="activities.outingtype",
    )
    types = apps.get_model("activities", "OutingType").objects.annotate(key=Cast("pk", CharField()))
    return types.exclude(key__in=decided.values("target_id"))


def forwards(apps, schema_editor):
    busseig = apps.get_model("equipment", "EquipmentList").objects.filter(name=BUSSEIG, active=True)
    defaults = apps.get_model("equipment", "EquipmentListDefault").objects
    chosen = defaults.filter(outing_type__isnull=False).values("outing_type")
    for equipment_list in busseig:
        for kind in _untouched(apps).filter(is_diving=True).exclude(pk__in=chosen):
            defaults.create(equipment_list=equipment_list, outing_type=kind)
    schema_editor.connection.check_constraints()  # si no, la migració següent no pot tocar la taula


def backwards(apps, schema_editor):
    defaults = apps.get_model("equipment", "EquipmentListDefault").objects
    defaults.filter(
        equipment_list__name=BUSSEIG, outing_type__in=_untouched(apps).values("pk")
    ).delete()
    schema_editor.connection.check_constraints()  # si no, la migració següent no pot tocar la taula


class Migration(migrations.Migration):
    dependencies = [("equipment", "0016_equipment_lists")]

    operations = [migrations.RunPython(forwards, backwards)]
