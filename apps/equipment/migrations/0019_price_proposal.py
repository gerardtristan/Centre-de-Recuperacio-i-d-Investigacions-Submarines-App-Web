"""ENC-151 (b), decisió 134: el preu nou d'un material ja assignat, quan puja, espera que el
participant l'accepti (RN-M03-11). I l'ajust buit del text del correu que l'avisa (T-M00-08)."""

from django.db import migrations, models
from django.db.models import F, Q

KEY = "texts-equipment.avis-preu-material"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": KEY.split(".")[0],
            "value_type": "text",
            "initial_value": "",
            "max_length": 5000,
        },
    )


def unload(apps, schema_editor):
    # Només si no té cap versió: l'historial d'un text editat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("equipment", "0018_usage_price"),
        ("core", "0117_text_area_permissions"),
    ]

    operations = [
        migrations.AddField(
            model_name="equipmentassignment",
            name="proposed_price_cents",
            field=models.PositiveIntegerField(
                blank=True, null=True, verbose_name="preu nou per acceptar (cèntims)"
            ),
        ),
        migrations.AddConstraint(
            model_name="equipmentassignment",
            constraint=models.CheckConstraint(
                condition=Q(proposed_price_cents__isnull=True)
                | Q(proposed_price_cents__gt=F("participant_price_cents")),
                name="assignment_proposal_rises",
            ),
        ),
        migrations.RunPython(load, unload),
    ]
