# ENC-151 (RN-M03-11): preu d'ús per dia del material del club, amb versions. La 0017 és la de l'ENC-148 (c):
# en integrar-les, aquesta en passa a dependre.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("equipment", "0017_busseig_by_default"),
    ]

    operations = [
        migrations.CreateModel(
            name="UsagePrice",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "member_price_cents",
                    models.PositiveIntegerField(
                        blank=True, null=True, verbose_name="preu de soci per dia (cèntims)"
                    ),
                ),
                (
                    "non_member_price_cents",
                    models.PositiveIntegerField(
                        blank=True, null=True, verbose_name="preu de no soci per dia (cèntims)"
                    ),
                ),
                ("valid_from", models.DateField(verbose_name="vigent des de")),
                (
                    "equipment_type",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="equipment.equipmenttype",
                        verbose_name="tipus",
                    ),
                ),
            ],
            options={
                "verbose_name": "preu d'ús",
                "verbose_name_plural": "preus d'ús",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("equipment_type", "valid_from"), name="usage_price_unique_start"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(
                                ("member_price_cents", None), ("non_member_price_cents", None)
                            ),
                            models.Q(
                                ("member_price_cents__isnull", False),
                                ("non_member_price_cents__isnull", False),
                            ),
                            _connector="OR",
                        ),
                        name="usage_price_both_or_none",
                    ),
                ],
            },
        ),
    ]
