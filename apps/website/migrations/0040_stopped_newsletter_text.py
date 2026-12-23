"""ENC-066 (P-1230 B, decisió 131): l'ajust buit (el text per defecte del codi, `email_texts.py`)
del correu que avisa que el butlletí s'ha aturat, com els de la `0037`."""

from django.db import migrations

AREA = "texts-website"
NAMES = ("butlleti-aturat",)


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
    # Només els que no tenen cap versió: l'historial d'un text editat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(
        key__in=[f"{AREA}.{name}" for name in NAMES], versions__isnull=True
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("website", "0039_newsletter_excluded_preferences"),
    ]

    operations = [migrations.RunPython(load, unload)]
