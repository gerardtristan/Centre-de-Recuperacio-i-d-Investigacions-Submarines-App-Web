"""P-545 (decisió 115; RN-M02-60): `ResearchDocument`, els documents de recerca del departament
que es veuen a «Resultats ambientals»."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0028_environment_photo_author_person"),
        ("core", "0100_research_document_kind"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ResearchDocument",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("title", models.CharField(max_length=200, verbose_name="títol")),
                ("uploaded_at", models.DateTimeField(auto_now_add=True, verbose_name="pujat")),
                (
                    "department",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="core.department",
                        verbose_name="departament",
                    ),
                ),
                (
                    "file",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="core.privatefile",
                        verbose_name="fitxer",
                    ),
                ),
                (
                    "uploaded_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="pujat per",
                    ),
                ),
            ],
            options={
                "verbose_name": "document de recerca",
                "verbose_name_plural": "documents de recerca",
                "ordering": ["-uploaded_at", "-pk"],
            },
        ),
    ]
