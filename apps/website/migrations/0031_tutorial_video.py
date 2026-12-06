"""T-M07-10c (RN-M07-26): el vídeo d'un tutorial, un MP4 de la biblioteca."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("website", "0030_page_editors"),
    ]

    operations = [
        migrations.AddField(
            model_name="tutorial",
            name="video",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="website.mediaasset",
                verbose_name="vídeo",
            ),
        ),
    ]
