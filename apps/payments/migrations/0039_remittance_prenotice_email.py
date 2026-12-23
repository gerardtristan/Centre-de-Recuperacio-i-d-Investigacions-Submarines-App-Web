"""ENC-091: el correu de l'avís previ de cada rebut, per aturar-lo si la remesa s'anul·la abans que
surti. Els rebuts que ja hi ha queden sense; reversible."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0125_saved_card_notice_permission"),
        ("payments", "0038_saved_card_prenotice"),
    ]

    operations = [
        migrations.AddField(
            model_name="directdebititem",
            name="prenotice_email",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="core.outgoingemail",
            ),
        ),
    ]
