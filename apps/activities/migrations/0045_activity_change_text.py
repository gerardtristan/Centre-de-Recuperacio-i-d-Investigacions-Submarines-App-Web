"""ENC-083 (RN-M02-18, L-M02-04): l'ajust buit del text del correu `canvi-programa` quan el canvi és de
tota l'activitat (`email_texts.py`), amb el patró de la 0037. Només dades: cap canvi d'esquema."""

from django.db import migrations

AREA = "texts-activities"
KEY = f"{AREA}.canvi-programa-activitat"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": AREA, "value_type": "text", "initial_value": "", "max_length": 5000,
        },
    )  # fmt: skip


def unload(apps, schema_editor):
    # Només si no té cap versió: l'historial d'un text editat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("activities", "0044_attachment_withdrawn_and_map_service")]

    operations = [migrations.RunPython(load, unload)]
