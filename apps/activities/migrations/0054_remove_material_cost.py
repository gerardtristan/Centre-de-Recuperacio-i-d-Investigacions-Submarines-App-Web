"""ENC-149 (decisions 134 i 138): el cost de material previst surt sol (RN-M09-06) i les cinc
columnes del cost desat a cada activitat s'esborren. Abans, el que algú va escriure a mà (un valor
diferent de l'estàndard, o amb un motiu) passa al registre d'activitat, amb l'estàndard i el motiu.

Enrere, les columnes tornen amb els valors escrits a mà, trets del registre, que no s'esborra. Es
perden les còpies de l'estàndard de les altres activitats i els avisos de recalcular pendents."""

from django.db import migrations
from django.db.models import F, Q

ACTION = "activities.activity.material_cost_changed"
ORIGIN = "activities.0054_remove_material_cost"
FIELD = "material_cost_cents"


def log(apps, schema_editor):
    Activity = apps.get_model("activities", "Activity")
    AuditEntry = apps.get_model("core", "AuditEntry")
    # Sense estàndard, qualsevol cost es va escriure a mà.
    by_hand = Q(material_cost_cents__isnull=False) & (
        Q(standard_material_cost_cents__isnull=True)
        | ~Q(material_cost_cents=F("standard_material_cost_cents"))
    )
    AuditEntry.objects.bulk_create(
        AuditEntry(
            actor_kind="system",
            actor_origin=ORIGIN,
            action=ACTION,
            target_type="activities.activity",
            target_id=str(pk),
            field=FIELD,
            old_value=cost,
            reason=note,
            details={"standard_material_cost_cents": standard},
        )
        for pk, cost, standard, note in Activity.objects.filter(by_hand | ~Q(material_cost_note=""))
        .order_by("pk")
        .values_list(
            "pk", "material_cost_cents", "standard_material_cost_cents", "material_cost_note"
        )
    )


def restore(apps, schema_editor):
    Activity = apps.get_model("activities", "Activity")
    entries = apps.get_model("core", "AuditEntry").objects.filter(action=ACTION)
    for entry in entries.filter(actor_origin=ORIGIN).order_by("pk"):
        Activity.objects.filter(pk=entry.target_id).update(
            material_cost_cents=entry.old_value,
            standard_material_cost_cents=entry.details["standard_material_cost_cents"],
            material_cost_note=entry.reason,
        )


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0053_custom_fields"),
        ("core", "0145_activity_journey_texts"),
    ]

    operations = [
        migrations.RunPython(log, restore),
        migrations.RemoveField(model_name="activity", name="material_cost_cents"),
        migrations.RemoveField(model_name="activity", name="standard_material_cost_cents"),
        migrations.RemoveField(model_name="activity", name="material_cost_note"),
        migrations.RemoveField(model_name="activity", name="material_cost_outdated"),
        migrations.RemoveField(model_name="activity", name="material_cost_moved"),
    ]
