"""ENC-180 (P-1332 B, decisió 140): el projecte, opcional, d'un document de recerca. Els que ja hi
ha es queden sense projecte. Reversible: en desfer-la es perd només aquest lligam."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("activities", "0054_remove_material_cost")]

    operations = [
        migrations.AddField(
            model_name="researchdocument",
            name="project",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="research_documents",
                to="activities.environmentalproject",
                verbose_name="projecte",
            ),
        ),
    ]
