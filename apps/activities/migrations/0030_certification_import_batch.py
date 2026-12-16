"""T-M02-31 (decisió 115): el lot que ha creat cada titulació importada de Cluber (nul per a la
resta), per desfer-lo."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0029_research_documents"),
        ("core", "0101_importbatch_kind_certifications"),
    ]

    operations = [
        migrations.AddField(
            model_name="divercertification",
            name="import_batch",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="core.importbatch",
                verbose_name="lot d'importació",
            ),
        ),
    ]
