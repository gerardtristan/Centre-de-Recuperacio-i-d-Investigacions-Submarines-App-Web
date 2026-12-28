"""ENC-134 (decisió 134; RN-M06-29; VC-84): l'ajust `activities.filing_identity_copy`, si les
homologacions demanen una còpia del DNI. Neix apagat (P-1272). El permís per editar-lo és AJ02-32
(`core/0138`)."""

from django.db import migrations

KEY = "activities.filing_identity_copy"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={"module": "activities", "value_type": "boolean", "initial_value": False},
    )


def unload(apps, schema_editor):
    # Només si no té cap versió: l'historial d'un valor canviat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("activities", "0048_filing_waiting_days")]

    operations = [migrations.RunPython(load, unload)]
