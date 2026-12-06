"""T-M07-08 (el que quedava): notícies per pàgina a `/noticies/`. Valor inicial nostre (P-760,
configurable); l'edita qui té «Sí» a l'apartat «website» dels ajustos."""

from django.db import migrations

KEY = "website.news_page_size"


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    Setting.objects.get_or_create(
        key=KEY,
        defaults={
            "module": "website",
            "value_type": "integer",
            "initial_value": 10,
            "min_value": 5,
            "max_value": 50,
        },
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [("website", "0027_redirects")]

    operations = [migrations.RunPython(load, unload)]
