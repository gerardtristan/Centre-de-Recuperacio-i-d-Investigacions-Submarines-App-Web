"""T-M02-31 (decisió 115): tipus de lot `certifications` per a la importació de titulacions de
Cluber, que així es pot desfer."""

from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0100_research_document_kind"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="importbatch",
            name="importbatch_kind_valid",
        ),
        migrations.AlterField(
            model_name="importbatch",
            name="kind",
            field=models.CharField(
                choices=[
                    ("cluber", "Cluber"),
                    ("bank_statement", "Extracte bancari"),
                    ("licences", "Llicències del 01"),
                    ("equipment", "Inventari de material"),
                    ("certifications", "Titulacions de Cluber"),
                ],
                max_length=20,
                verbose_name="tipus",
            ),
        ),
        migrations.AddConstraint(
            model_name="importbatch",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    (
                        "kind__in",
                        ["cluber", "bank_statement", "licences", "equipment", "certifications"],
                    )
                ),
                name="importbatch_kind_valid",
            ),
        ),
    ]
