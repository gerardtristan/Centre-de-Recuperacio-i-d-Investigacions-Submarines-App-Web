"""ENC-135 (decisió 134; VC-79): l'ajust `activities.filing_waiting_days`, els dies del filtre «A la
federació des de fa més de N dies» de les homologacions (30 d'inici, d'1 a 365). El permís per
editar-lo és AJ02-31 (`core/0133`)."""

from django.db import migrations

KEY = "activities.filing_waiting_days"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "activities",
            "value_type": "integer",
            "initial_value": 30,
            "min_value": 1,
            "max_value": 365,
        },
    )


def unload(apps, schema_editor):
    # Només si no té cap versió: l'historial d'un valor canviat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("activities", "0047_session_reinforcement_request")]

    operations = [migrations.RunPython(load, unload)]
