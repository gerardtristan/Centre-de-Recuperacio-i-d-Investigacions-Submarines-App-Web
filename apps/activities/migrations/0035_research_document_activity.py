"""R18-15 (P-1111, RN-M02-68): l'adjunt privat d'una sortida de medi ambient és un
`ResearchDocument` lligat a la sortida (`activity`, buit als documents del departament).

Depèn de la 0031, l'última de `master`: les PR obertes amb la 0032 (R18-05 i R18-07) hi
renumeraran en rebasar."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("activities", "0034_enrolment_requirements_acceptance")]

    operations = [
        migrations.AddField(
            model_name="researchdocument",
            name="activity",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="research_documents",
                to="activities.activity",
                verbose_name="sortida",
            ),
        ),
    ]
