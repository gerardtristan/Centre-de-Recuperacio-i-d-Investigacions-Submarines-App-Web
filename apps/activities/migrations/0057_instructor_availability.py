"""ENC-171 (decisió 134; RN-M02-73): quan pot, o no pot, cada instructor. Taula nova i buida, sense
cap camp de text. Reversible: en desfer-la es perd el que han dit."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0056_saved_activity"),
        ("core", "0151_wave_7_settings"),
    ]

    operations = [
        migrations.CreateModel(
            name="InstructorAvailability",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("can", models.BooleanField(verbose_name="pot")),
                ("starts_on", models.DateField(verbose_name="des del dia")),
                (
                    "ends_on",
                    models.DateField(blank=True, null=True, verbose_name="fins al dia"),
                ),
                ("weekly", models.BooleanField(default=False, verbose_name="cada setmana")),
                (
                    "starts_at",
                    models.TimeField(blank=True, null=True, verbose_name="des de les"),
                ),
                (
                    "ends_at",
                    models.TimeField(blank=True, null=True, verbose_name="fins a les"),
                ),
                (
                    "person",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="+",
                        to="core.person",
                        verbose_name="instructor",
                    ),
                ),
            ],
            options={
                "verbose_name": "disponibilitat d'un instructor",
                "verbose_name_plural": "disponibilitat dels instructors",
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(("ends_on", None), ("weekly", True))
                        | models.Q(("ends_on__gte", models.F("starts_on"))),
                        name="availability_ends_after_start",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("ends_at", None), ("starts_at", None))
                        | models.Q(
                            ("ends_at__gt", models.F("starts_at")), ("starts_at__isnull", False)
                        ),
                        name="availability_both_hours_or_none",
                    ),
                ],
            },
        ),
    ]
