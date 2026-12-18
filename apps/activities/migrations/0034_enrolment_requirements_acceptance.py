"""R18-08 (P-1104, RN-M02-65): qui accepta els requisits que falten a una inscripció, quan i per què."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0033_catalogue_levels_requirements"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="enrolment",
            name="requirements_accepted_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="requisits acceptats el"
            ),
        ),
        migrations.AddField(
            model_name="enrolment",
            name="requirements_accepted_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
                verbose_name="requisits acceptats per",
            ),
        ),
        migrations.AddField(
            model_name="enrolment",
            name="requirements_accepted_reason",
            field=models.TextField(blank=True, verbose_name="motiu de l'acceptació"),
        ),
        migrations.AddConstraint(
            model_name="enrolment",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("requirements_accepted_at__isnull", True),
                    models.Q(
                        ("requirements_accepted_by__isnull", False),
                        models.Q(("requirements_accepted_reason", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="enrolment_accepted_needs_reason_and_by",
            ),
        ),
    ]
