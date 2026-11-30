"""T-M07-26 (RN-M07-24): la revisió de l'esborrany enviada a revisió i qui l'hi va enviar."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("website", "0025_join_emails"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="pagedraft",
            name="review_requested_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
                verbose_name="enviat a revisar per",
            ),
        ),
        migrations.AddField(
            model_name="pagedraft",
            name="review_revision",
            field=models.PositiveIntegerField(
                blank=True, null=True, verbose_name="revisió enviada a revisar"
            ),
        ),
    ]
