"""Decisió 121 (T-DX-263; RN-M05a-04): l'identificador de creditor del club és un ajust de text.
Buit de bon principi: es fa servir el de la variable d'entorn `SEPA_CREDITOR_IDENTIFIER`. No és
un import: sense data d'entrada en vigor. Els permisos, `core/0105`."""

from django.db import migrations

KEY = "payments.sepa_creditor_identifier"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "payments",
            "value_type": "text",
            "initial_value": "",
            "max_length": 35,
        },
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0105_creditor_identifier_permissions"),
        ("payments", "0030_card_unconfirmed_settings"),
    ]

    operations = [migrations.RunPython(load, unload)]
