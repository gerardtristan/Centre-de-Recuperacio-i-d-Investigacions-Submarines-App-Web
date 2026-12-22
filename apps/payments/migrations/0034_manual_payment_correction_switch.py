"""ENC-017 (P-333 A, oberta): `payments.manual_payment_correction_enabled`, l'interruptor que deixa
corregir un pagament registrat a mà, apagat (D2, irreversible: diners; no s'encén a producció
sense la resposta del tresorer). Les cel·les, `core/0116`."""

from django.db import migrations

KEY = "payments.manual_payment_correction_enabled"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY, defaults={"module": "payments", "value_type": "boolean", "initial_value": False}
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0116_manual_payment_correction_permissions"),
        ("payments", "0033_unmatched_notification_decisions"),
    ]

    operations = [migrations.RunPython(load, unload)]
