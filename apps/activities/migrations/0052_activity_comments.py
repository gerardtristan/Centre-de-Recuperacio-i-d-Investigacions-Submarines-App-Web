"""ENC-146 (b) (decisió 134; RN-M02-68): els comentaris del fil d'una activitat de medi ambient i els
seus fitxers. Enrere, esborra les dues taules."""

import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0051_initial_activity_types"),
        ("core", "0145_activity_journey_texts"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ActivityComment",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("text", models.TextField(verbose_name="text")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="publicat")),
                (
                    "submission",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        unique=True,
                        verbose_name="clau d'enviament",
                    ),
                ),
                (
                    "withdrawn_at",
                    models.DateTimeField(blank=True, null=True, verbose_name="retirat el"),
                ),
                (
                    "withdrawn_reason",
                    models.CharField(
                        blank=True, max_length=300, verbose_name="motiu de la retirada"
                    ),
                ),
                (
                    "activity",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="comments",
                        to="activities.activity",
                        verbose_name="activitat",
                    ),
                ),
                (
                    "author",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="autor",
                    ),
                ),
                (
                    "withdrawn_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="retirat per",
                    ),
                ),
            ],
            options={
                "verbose_name": "comentari d'una activitat",
                "verbose_name_plural": "comentaris d'una activitat",
                "ordering": ["created_at", "pk"],
            },
        ),
        migrations.CreateModel(
            name="ActivityCommentFile",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("name", models.CharField(max_length=255, verbose_name="nom")),
                (
                    "comment",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="files",
                        to="activities.activitycomment",
                        verbose_name="comentari",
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
            ],
            options={
                "verbose_name": "fitxer d'un comentari",
                "verbose_name_plural": "fitxers d'un comentari",
                "ordering": ["pk"],
            },
        ),
        migrations.AddConstraint(
            model_name="activitycomment",
            constraint=models.CheckConstraint(
                condition=models.Q(("text", ""), _negated=True), name="activity_comment_has_text"
            ),
        ),
        migrations.AddConstraint(
            model_name="activitycomment",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("withdrawn_at", None), ("withdrawn_by", None), ("withdrawn_reason", "")
                    ),
                    models.Q(
                        ("withdrawn_at__isnull", False),
                        ("withdrawn_by__isnull", False),
                        models.Q(("withdrawn_reason", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="activity_comment_withdrawn_has_reason",
            ),
        ),
    ]
