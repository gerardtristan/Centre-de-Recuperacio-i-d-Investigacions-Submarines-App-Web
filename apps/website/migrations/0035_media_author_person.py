"""T-M02-59 (P-849, decisió 111, provisional): l'autor d'una foto de la web, si és una persona de la
plataforma (opcional). En esborrar-ne les dades, el crèdit passa a `website.unknown_author`."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0094_client_exception_months"),
        ("website", "0034_credits_youtube_notice"),
    ]

    operations = [
        migrations.AddField(
            model_name="mediaasset",
            name="author_person",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="+",
                to="core.person",
                verbose_name="autor (persona de la plataforma)",
            ),
        ),
    ]
