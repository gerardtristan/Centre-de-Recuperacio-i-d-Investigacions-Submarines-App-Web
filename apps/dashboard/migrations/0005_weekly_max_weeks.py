"""T-M08-11b (P-833): `dashboard.weekly_max_weeks`, 14 d'inici, d'1 a 53 (la 0006 el porta a 54).
Si el període té més setmanes, «Inscripcions per setmana» es desglossa per mes: amb 14, cap
trimestre (13 o 14 setmanes de dilluns a dilluns) i l'any (53 o, alguns anys, 54) sí. El permís per editar-lo, `settings.edit.dashboard.
weekly_max_weeks` (l'Administrador), és del catàleg del nucli (core/0093)."""

from django.db import migrations

KEY = "dashboard.weekly_max_weeks"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "dashboard",
            "value_type": "integer",
            "initial_value": 14,
            "min_value": 1,
            "max_value": 53,
        },
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [("dashboard", "0004_layout")]

    operations = [migrations.RunPython(load, unload)]
