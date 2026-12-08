"""T-M02-62 (P-895, decisió 113): l'ajust `members.people_search_per_hour`, les cerques del
selector de persones que pot fer un compte en una hora (30 per defecte, d'1 a 500). A l'apartat
«Socis» dels ajustos; el permís per editar-lo, `core/0096`."""

from django.db import migrations

KEY = "members.people_search_per_hour"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={"module": "members", "value_type": "integer", "initial_value": 30,
                  "min_value": 1, "max_value": 500, "affects_money": False,
                  "effective_dated": False},
    )  # fmt: skip


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0096_people_search_per_hour_permission"),
        ("members", "0026_licence_copy"),
    ]

    operations = [migrations.RunPython(load, unload)]
