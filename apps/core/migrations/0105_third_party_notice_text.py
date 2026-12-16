"""T-DX-265 (P-944, opció B; decisió 120): l'ajust buit (el text per defecte del codi) del
paràgraf de protecció de dades que s'afegeix al primer correu d'una persona les dades de la qual
pot haver donat una altra, a l'àrea de socis (`texts-members`, T-M00-08d; patró de la 0086).
L'apartat ja té els permisos de l'àrea: cap cel·la nova de la matriu."""

from django.db import migrations

KEY = "texts-members.avis-dades-d-una-altra-persona"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "texts-members",
            "value_type": "text",
            "initial_value": "",
            "max_length": 5000,
        },
    )


def unload(apps, schema_editor):
    # Només si no té cap versió: l'historial d'un text editat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0104_physical_card_kind_and_permissions")]

    operations = [migrations.RunPython(load, unload)]
