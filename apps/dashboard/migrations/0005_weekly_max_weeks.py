"""T-M08-11b (P-833): `dashboard.weekly_max_weeks`, 13 d'inici, d'1 a 53. Si el període té més
setmanes, «Inscripcions per setmana» es desglossa per mes. L'edita l'administrador amb «Sí» de
l'apartat «dashboard» (sense permís propi al catàleg del nucli: la pantalla d'ajustos en mostra la
clau)."""

from django.db import migrations

KEY = "dashboard.weekly_max_weeks"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "dashboard",
            "value_type": "integer",
            "initial_value": 13,
            "min_value": 1,
            "max_value": 53,
        },
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [("dashboard", "0004_layout")]

    operations = [migrations.RunPython(load, unload)]
