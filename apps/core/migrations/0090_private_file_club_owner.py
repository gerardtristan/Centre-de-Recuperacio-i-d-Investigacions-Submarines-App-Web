"""T-M09-32 (decisió 108, P-592 C, provisional): el PDF d'una factura a una empresa és del club,
sense persona propietària, i només l'obre MG9. Cap altre tipus de fitxer no pot quedar sense
propietari (restricció a la base de dades)."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0089_public_home_permission"),
    ]

    operations = [
        migrations.AlterField(
            model_name="privatefile",
            name="owner",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="core.person",
                verbose_name="propietari",
            ),
        ),
        migrations.AddConstraint(
            model_name="privatefile",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("owner__isnull", False), ("kind", "issued_invoice"), _connector="OR"
                ),
                name="private_file_owner_or_club_invoice",
            ),
        ),
    ]
