"""ENC-164 (decisió 134; RN-M02-71): les dades pròpies del club i els seus valors. Neixen buides.
Enrere, esborra les taules."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0052_activity_comments"),
    ]

    operations = [
        migrations.CreateModel(
            name="CustomField",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("name", models.CharField(max_length=80, unique=True, verbose_name="nom")),
                ("help_text", models.CharField(blank=True, max_length=200, verbose_name="ajuda")),
                (
                    "kind",
                    models.CharField(
                        choices=[
                            ("number", "Nombre"),
                            ("euros", "Import en euros"),
                            ("text", "Text curt"),
                            ("long_text", "Text llarg"),
                            ("yes_no", "Sí o no"),
                            ("date", "Data"),
                            ("choice", "Una opció d'una llista"),
                            ("choices", "Una opció o més d'una llista"),
                        ],
                        max_length=10,
                        verbose_name="tipus de dada",
                    ),
                ),
                ("unit", models.CharField(blank=True, max_length=20, verbose_name="unitat")),
                ("options", models.TextField(blank=True, verbose_name="opcions de la llista")),
                (
                    "shown_in",
                    models.CharField(
                        choices=[
                            ("results", "Als resultats d'«Impacte ambiental»"),
                            ("activity", "A la fitxa de l'activitat"),
                        ],
                        max_length=10,
                        verbose_name="on surt",
                    ),
                ),
                ("required", models.BooleanField(default=False, verbose_name="obligatori")),
                ("order", models.PositiveSmallIntegerField(default=0, verbose_name="ordre")),
                ("active", models.BooleanField(default=True, verbose_name="actiu")),
                (
                    "outing_types",
                    models.ManyToManyField(
                        blank=True,
                        related_name="+",
                        to="activities.outingtype",
                        verbose_name="tipus d'activitat",
                    ),
                ),
                (
                    "subtypes",
                    models.ManyToManyField(
                        blank=True,
                        related_name="+",
                        to="activities.environmentalsubtype",
                        verbose_name="subtipus de medi ambient",
                    ),
                ),
            ],
            options={
                "verbose_name": "dada pròpia",
                "verbose_name_plural": "dades pròpies",
                "ordering": ["order", "name"],
            },
        ),
        migrations.CreateModel(
            name="CustomFieldValue",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "number",
                    models.DecimalField(
                        blank=True,
                        decimal_places=3,
                        max_digits=12,
                        null=True,
                        verbose_name="nombre",
                    ),
                ),
                (
                    "cents",
                    models.PositiveIntegerField(
                        blank=True, null=True, verbose_name="import (cèntims)"
                    ),
                ),
                ("text", models.TextField(blank=True, verbose_name="text")),
                (
                    "activity",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="custom_values",
                        to="activities.activity",
                        verbose_name="activitat",
                    ),
                ),
                (
                    "field",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="values",
                        to="activities.customfield",
                        verbose_name="dada pròpia",
                    ),
                ),
            ],
            options={
                "verbose_name": "valor d'una dada pròpia",
                "verbose_name_plural": "valors de dades pròpies",
            },
        ),
        migrations.AddConstraint(
            model_name="customfield",
            constraint=models.CheckConstraint(
                condition=models.Q(("unit", ""), ("kind", "number"), _connector="OR"),
                name="custom_field_unit_only_number",
            ),
        ),
        migrations.AddConstraint(
            model_name="customfield",
            constraint=models.CheckConstraint(
                condition=models.Q(("required", False), ("shown_in", "results"), _connector="OR"),
                name="custom_field_required_only_results",
            ),
        ),
        migrations.AddConstraint(
            model_name="customfieldvalue",
            constraint=models.UniqueConstraint(
                fields=("activity", "field"), name="custom_field_value_once_per_activity"
            ),
        ),
        migrations.AddConstraint(
            model_name="customfieldvalue",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("cents", None), ("number__isnull", False), ("text", "")),
                    models.Q(("cents__isnull", False), ("number", None), ("text", "")),
                    models.Q(
                        ("cents", None), ("number", None), models.Q(("text", ""), _negated=True)
                    ),
                    _connector="OR",
                ),
                name="custom_field_value_in_one_column",
            ),
        ),
    ]
