"""ENC-110 (P-1253 A, decisió 132; RN-M02-15): cada classe de reforç diu de quina proposta és, i en
donar-se de baixa només es continua devent la que ja ha començat. Una columna nova i buida: cap fila
no canvia, i una classe d'abans, sense proposta, compta per a totes, com fins ara."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("activities", "0046_refund_proposal_per_charge")]

    operations = [
        migrations.AddField(
            model_name="session",
            name="reinforcement_request",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name="sessions", to="activities.reinforcementrequest",
                verbose_name="proposta de reforç",
            ),
        ),
    ]  # fmt: skip
