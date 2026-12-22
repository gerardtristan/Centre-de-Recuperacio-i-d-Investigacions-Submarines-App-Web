"""ENC-018 (T-M00-08): l'ajust buit (el text per defecte del codi, `email_texts.py`) del
correu del càrrec del lloguer, amb el permís de `core/0117`."""

from django.db import migrations

KEY = "texts-equipment.avis-carrec-lloguer"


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
        ("equipment", "0013_centre_base_price"),
        ("core", "0117_text_area_permissions"),
    ]

    operations = [migrations.RunPython(load, unload)]
