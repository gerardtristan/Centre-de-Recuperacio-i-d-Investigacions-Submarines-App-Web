"""ENC-076 (P-1136 C, decisió 131; RN-M02-67): les sol·licituds de baixa d'una activitat i els
ajustos buits dels dos correus de la resposta (`email_texts.py`), amb el patró de la 0037."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

AREA = "texts-activities"
NAMES = ["resposta-baixa-acceptada", "resposta-baixa-no-acceptada"]


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for name in NAMES:
        Setting.objects.get_or_create(
            key=f"{AREA}.{name}",
            defaults={
                "module": AREA,
                "value_type": "text",
                "initial_value": "",
                "max_length": 5000,
            },
        )


def unload(apps, schema_editor):
    # Només els que no tenen cap versió: l'historial d'un text editat no s'esborra mai.
    keys = [f"{AREA}.{name}" for name in NAMES]
    apps.get_model("core", "Setting").objects.filter(key__in=keys, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0042_rejected_certifications"),
        ("core", "0122_declared_certifications_permission"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="LeaveRequest",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("reason", models.TextField(verbose_name="motiu")),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "Pendent"),
                            ("accepted", "Acceptada"),
                            ("refused", "No acceptada"),
                        ],
                        default="pending",
                        max_length=8,
                        verbose_name="estat",
                    ),
                ),
                (
                    "decided_at",
                    models.DateTimeField(blank=True, null=True, verbose_name="resolta el"),
                ),
                (
                    "decision_reason",
                    models.TextField(blank=True, verbose_name="motiu de la resposta"),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "decided_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="resolta per",
                    ),
                ),
                (
                    "enrolment",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="leave_requests",
                        to="activities.enrolment",
                        verbose_name="inscripció",
                    ),
                ),
            ],
            options={
                "verbose_name": "sol·licitud de baixa d'una activitat",
                "verbose_name_plural": "sol·licituds de baixa d'activitats",
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("status", "pending")),
                        fields=("enrolment",),
                        name="activities_leave_one_pending",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(
                                ("decided_at", None),
                                ("decided_by", None),
                                ("decision_reason", ""),
                                ("status", "pending"),
                            ),
                            models.Q(
                                ("decided_at__isnull", False),
                                ("decided_by__isnull", False),
                                ("status__in", ["accepted", "refused"]),
                                models.Q(("decision_reason", ""), _negated=True),
                            ),
                            _connector="OR",
                        ),
                        name="activities_leave_decided_with_reason",
                    ),
                ],
            },
        ),
        migrations.RunPython(load, unload),
    ]
