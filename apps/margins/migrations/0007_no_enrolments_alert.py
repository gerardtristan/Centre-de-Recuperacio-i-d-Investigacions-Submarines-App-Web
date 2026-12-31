"""ENC-182 (b) (RN-M09-14; P-1354 B, decisió 142): l'avís d'una activitat que tanca les inscripcions
sense ningú i té costos (`NoEnrolmentsAlert`, només INSERT, un per activitat), i el seu text
editable, buit (val el del codi), a l'àrea de textos del 09 (`expenses/0013`)."""

import django.db.models.deletion
from django.db import migrations, models

KEY = "texts-expenses.avis-sense-inscrits"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "texts-expenses",
            "value_type": "text",
            "initial_value": "",
            "max_length": 5000,
        },
    )


def unload(apps, schema_editor):
    """Només si ningú no l'ha editat: l'historial d'un text no s'esborra mai."""
    settings = apps.get_model("core", "Setting").objects
    settings.filter(key=KEY, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0057_instructor_availability"),
        ("expenses", "0013_email_texts"),
        ("margins", "0006_period_length"),
    ]

    operations = [
        migrations.CreateModel(
            name="NoEnrolmentsAlert",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "cost_cents",
                    models.PositiveBigIntegerField(verbose_name="costos previstos (cèntims)"),
                ),
                ("sent_at", models.DateTimeField(auto_now_add=True, verbose_name="enviat")),
                (
                    "activity",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="activities.activity",
                        verbose_name="activitat",
                    ),
                ),
            ],
            options={
                "verbose_name": "avís de tancada sense inscrits",
                "verbose_name_plural": "avisos de tancada sense inscrits",
                "ordering": ["pk"],
            },
        ),
        migrations.RunPython(load, unload),
    ]
