"""ENC-018 (c), segona part (P-383 B, decisió 130): els ajustos buits dels avisos a la tresoreria (el
text per defecte del codi, `email_texts.py`), a l'àrea que crea la 0035. Una migració no importa el
codi de l'app: còpia fixa de les claus."""

from django.db import migrations

AREA = "texts-payments"
NAMES = [
    "avis-pagament-revisar",
    "quota-targeta-no-cobrada",
    "quota-targeta-revisar",
    "quota-targeta-comprovar",
    "avis-mandat-revocat-remesa",
    "avis-liquidacio-rebutjada",
]


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for name in NAMES:
        Setting.objects.get_or_create(
            key=f"{AREA}.{name}",
            defaults={
                "module": AREA,
                "value_type": "text",
                "initial_value": "",
                "max_length": 5000,
            },
        )


def unload(apps, schema_editor):
    """Només els textos sense cap versió: l'historial d'un text editat no s'esborra mai."""
    keys = [f"{AREA}.{name}" for name in NAMES]
    apps.get_model("core", "Setting").objects.filter(key__in=keys, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("payments", "0035_email_texts")]

    operations = [migrations.RunPython(load, unload)]
