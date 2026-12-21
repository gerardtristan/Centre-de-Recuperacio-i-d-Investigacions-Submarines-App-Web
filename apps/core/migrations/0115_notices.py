"""ENC-004 (P-1200 A): la safata d'avisos dins la plataforma, un avís per compte (`core.Notice`)."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0114_board_dashboard_and_secretary_guest_links"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Notice",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("title", models.CharField(max_length=200, verbose_name="títol")),
                ("text", models.TextField(blank=True, verbose_name="text")),
                ("url", models.CharField(blank=True, max_length=200, verbose_name="enllaç")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="data")),
                ("read_at", models.DateTimeField(blank=True, null=True, verbose_name="llegit el")),
                (
                    "account",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="notices",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="compte",
                    ),
                ),
            ],
            options={
                "verbose_name": "avís",
                "verbose_name_plural": "avisos",
                "ordering": ["-created_at", "-id"],
                "indexes": [
                    models.Index(fields=["account", "read_at"], name="notice_account_read_idx")
                ],
            },
        ),
    ]
