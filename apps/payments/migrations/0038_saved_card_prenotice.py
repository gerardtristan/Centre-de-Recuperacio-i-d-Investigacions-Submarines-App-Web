"""P-302, opció B (decisió 131): l'avís previ del cobrament amb la targeta guardada, els dies
d'antelació (5 [A validar: tresorer]) i l'ajust buit del seu text. El permís, `core/0125`."""

import django.db.models.deletion
from django.db import migrations, models

DAYS = "payments.saved_card_notice_days"
AREA = "texts-payments"
TEXT = f"{AREA}.avis-previ-targeta"


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    Setting.objects.get_or_create(
        key=DAYS,
        defaults={
            "module": "payments",
            "value_type": "integer",
            "initial_value": 5,
            "min_value": 1,
            "max_value": 30,
        },
    )
    Setting.objects.get_or_create(
        key=TEXT,
        defaults={"module": AREA, "value_type": "text", "initial_value": "", "max_length": 5000},
    )


def unload(apps, schema_editor):
    """L'ajust dels dies es queda, com els altres de pagaments; el text, només si s'ha editat."""
    apps.get_model("core", "Setting").objects.filter(key=TEXT, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0118_remove_refund_propose_permission"),
        ("payments", "0037_refund_email_text"),
    ]

    operations = [
        migrations.CreateModel(
            name="SavedCardPreNotice",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("amount_cents", models.PositiveIntegerField(verbose_name="import (cèntims)")),
                ("charge_on", models.DateField(verbose_name="dia del cobrament")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "card",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="payments.savedcard",
                    ),
                ),
                (
                    "charge",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="core.charge",
                    ),
                ),
                (
                    "email",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="core.outgoingemail",
                    ),
                ),
            ],
            options={
                "verbose_name": "avís previ de cobrament amb la targeta",
                "verbose_name_plural": "avisos previs de cobrament amb la targeta",
            },
        ),
        migrations.RunPython(load, unload),
    ]
