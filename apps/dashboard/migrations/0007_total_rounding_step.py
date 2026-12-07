"""P-847 (decisió 111): `dashboard.total_rounding_step`, 5 d'inici, d'1 a 100. Un total d'un
desglossament amb cap grup amagat surt arrodonit al múltiple més proper, amb «≈». El permís per
editar-lo, `settings.edit.dashboard.total_rounding_step` (l'Administrador), és del catàleg del
nucli (core/0095)."""

from django.db import migrations

KEY = "dashboard.total_rounding_step"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "dashboard",
            "value_type": "integer",
            "initial_value": 5,
            "min_value": 1,
            "max_value": 100,
        },
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [("dashboard", "0006_weekly_max_weeks_54")]

    operations = [migrations.RunPython(load, unload)]
