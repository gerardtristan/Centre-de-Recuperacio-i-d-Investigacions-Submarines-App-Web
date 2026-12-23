"""P-1117 C (decisió 131; RN-M02-66): una titulació declarada es pot rebutjar amb motiu, i l'ajust
VC-74, `activities.declared_certifications_enabled`, apaga les declaracions noves. Comença encès, com
fins ara. El permís per editar-lo és AJ02-29 (`core/0122`)."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

KEY = "activities.declared_certifications_enabled"


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={"module": "activities", "value_type": "boolean", "initial_value": True},
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0041_undo_authorisation_and_cost_moved"),
        ("core", "0118_remove_refund_propose_permission"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="divercertification",
            name="rejected_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="rebutjada el"),
        ),
        migrations.AddField(
            model_name="divercertification",
            name="rejected_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
                verbose_name="rebutjada per",
            ),
        ),
        migrations.AddField(
            model_name="divercertification",
            name="rejection_reason",
            field=models.TextField(blank=True, verbose_name="motiu del rebuig"),
        ),
        migrations.AddConstraint(
            model_name="divercertification",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("rejected_at__isnull", True),
                        ("rejected_by__isnull", True),
                        ("rejection_reason", ""),
                    ),
                    models.Q(
                        ("rejected_at__isnull", False),
                        ("rejected_by__isnull", False),
                        ("verified_by", None),
                        models.Q(("rejection_reason", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="divercert_rejected_with_reason",
            ),
        ),
        migrations.RunPython(load, unload),
    ]
