"""ENC-070b (P-229 A, decisió 131): l'ajust buit del correu al pagador quan el club li torna diners (el
text per defecte del codi, `email_texts.py`), a l'àrea que crea la 0035."""

from django.db import migrations

AREA = "texts-payments"
KEY = f"{AREA}.devolucio-feta"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": AREA,
            "value_type": "text",
            "initial_value": "",
            "max_length": 5000,
        },
    )


def unload(apps, schema_editor):
    """Només si no té cap versió: l'historial d'un text editat no s'esborra mai."""
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("payments", "0036_treasury_notice_texts")]

    operations = [migrations.RunPython(load, unload)]
