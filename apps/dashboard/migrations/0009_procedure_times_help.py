"""ENC-173 (P-488, RN-M08-03): el text d'ajuda editable, buit d'inici, de l'indicador «Quant triga
cada tràmit». Mateix patró que la 0001; el permís és el de la família."""

from django.db import migrations

CODES = ["procedure_times"]


def load(apps, schema_editor):
    for code in CODES:
        apps.get_model("core", "Setting").objects.get_or_create(
            key=f"dashboard.help_text.{code}",
            defaults={
                "module": "dashboard",
                "value_type": "text",
                "initial_value": "",
                "max_length": 300,
            },
        )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("dashboard", "0008_retire_small_group_settings"),
        ("core", "0151_wave_7_settings"),
    ]

    operations = [migrations.RunPython(load, unload)]
