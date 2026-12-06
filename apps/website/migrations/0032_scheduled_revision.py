"""Revisió del lot 3: la revisió de l'esborrany programat per publicar."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("website", "0031_tutorial_video"),
    ]

    operations = [
        migrations.AddField(
            model_name="scheduledaction",
            name="revision",
            field=models.PositiveIntegerField(
                blank=True, null=True, verbose_name="revisió programada"
            ),
        ),
    ]
