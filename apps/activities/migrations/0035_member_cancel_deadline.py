"""R18-10 (P-1106; RN-M02-67; VC-73): `activities.member_cancel_deadline_days`, els dies abans de
l'inici fins als quals el soci cancel·la una inscripció ja pagada (se'n crea una proposta de
devolució per al tresorer, mai una devolució automàtica). Per defecte 0: el soci només cancel·la
sense pagament. De 0 a 90. El permís per editar-lo és AJ02-28 (`core/0112`)."""

from django.db import migrations

KEY = "activities.member_cancel_deadline_days"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "activities",
            "value_type": "integer",
            "initial_value": 0,
            "min_value": 0,
            "max_value": 90,
        },
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [("activities", "0034_enrolment_requirements_acceptance")]

    operations = [migrations.RunPython(load, unload)]
