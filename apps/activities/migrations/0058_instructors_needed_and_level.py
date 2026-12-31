"""ENC-182 (P-1383 B i P-1384 B, decisió 142; RN-M02-74): quants instructors calen a cada sessió (1 a
les que ja hi ha) i la titulació d'instructor que demana cada curs del catàleg (buida: no es
comprova). Reversible: en desfer-la es perden només aquests dos valors."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("activities", "0057_instructor_availability")]

    operations = [
        migrations.AddField(
            model_name="session",
            name="instructors_needed",
            field=models.PositiveSmallIntegerField(default=1, verbose_name="instructors que calen"),
        ),
        migrations.AddConstraint(
            model_name="session",
            constraint=models.CheckConstraint(
                condition=models.Q(("instructors_needed__gte", 1)),
                name="session_needs_an_instructor",
            ),
        ),
        migrations.AddField(
            model_name="trainingcatalogueentry",
            name="instructor_level",
            field=models.ForeignKey(
                blank=True,
                help_text="El quadrant només proposa qui té aquest nivell o un de més alt, "
                "verificat o d'un curs del club. Buit: no es comprova.",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="activities.certificationlevel",
                verbose_name="titulació d'instructor que demana",
            ),
        ),
    ]
