"""P-982 (decisió 117; P0-5 de l'auditoria del disseny): el pagament amb targeta que no es
confirma. Dos ajustos, que farà servir la P0-5:

- `payments.card_unconfirmed_review_enabled`: l'interruptor, apagat (D2, irreversible: diners;
  no s'encén a producció sense la resposta del tresorer).
- `payments.card_unconfirmed_minutes`: passats aquests minuts sense confirmació del banc, l'intent
  passa a «a revisar». 30, de 5 a 1440.

Els permisos, `core/0103`."""

from django.db import migrations

SETTINGS = {
    "payments.card_unconfirmed_review_enabled": {"value_type": "boolean", "initial_value": False},
    "payments.card_unconfirmed_minutes": {
        "value_type": "integer",
        "initial_value": 30,
        "min_value": 5,
        "max_value": 1440,
    },
}


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for key, fields in SETTINGS.items():
        Setting.objects.get_or_create(key=key, defaults={"module": "payments", **fields})


def unload(apps, schema_editor):
    """Els ajustos es queden: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0103_settings_choice_labels_card_unconfirmed"),
        ("payments", "0029_transfer_reminder_days"),
    ]

    operations = [migrations.RunPython(load, unload)]
