"""ENC-167 (decisió 134; RN-M02-72): les activitats que cada persona s'ha guardat. Taula nova i
buida. Reversible: en desfer-la es perden les guardades."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0055_research_document_project"),
        ("core", "0151_wave_7_settings"),
    ]

    operations = [
        migrations.CreateModel(
            name="SavedActivity",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("saved_at", models.DateTimeField(auto_now_add=True, verbose_name="guardada el")),
                (
                    "activity",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="+",
                        to="activities.activity",
                        verbose_name="activitat",
                    ),
                ),
                (
                    "person",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="+",
                        to="core.person",
                        verbose_name="persona",
                    ),
                ),
            ],
            options={
                "verbose_name": "activitat guardada",
                "verbose_name_plural": "activitats guardades",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("person", "activity"), name="saved_activity_once"
                    )
                ],
            },
        ),
    ]
