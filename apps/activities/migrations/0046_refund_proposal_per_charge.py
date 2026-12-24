"""ENC-097 (RN-M02-13 i 15): una proposta de devolució per càrrec, i no per inscripció, perquè el
curs i cada reforç es paguen i es tornen a part. Només canvien les restriccions: cap fila no es toca
i les que ja hi ha, una per inscripció amb el seu càrrec, les compleixen."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("activities", "0045_activity_change_text")]

    operations = [
        migrations.AlterField(
            model_name="refundproposal",
            name="charge",
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.charge",
                verbose_name="càrrec",
            ),
        ),
        migrations.AlterField(
            model_name="refundproposal",
            name="enrolment",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name="refund_proposals",
                to="activities.enrolment", verbose_name="inscripció",
            ),
        ),
    ]  # fmt: skip
