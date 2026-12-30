"""ENC-180 (c), decisió 140: la marca «no li cal res més» d'una necessitat de material (P-1358). I
l'ajust buit del text del correu amb tots els enllaços de pagament d'un convidat (P-1357)."""

from django.db import migrations, models

KEY = "texts-equipment.avis-carrecs-convidat"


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
        ("equipment", "0019_price_proposal"),
        ("core", "0117_text_area_permissions"),
    ]

    operations = [
        migrations.AddField(
            model_name="equipmentneed",
            name="enough",
            field=models.BooleanField(default=False, verbose_name="no li cal res més"),
        ),
        migrations.RunPython(load, unload),
    ]
