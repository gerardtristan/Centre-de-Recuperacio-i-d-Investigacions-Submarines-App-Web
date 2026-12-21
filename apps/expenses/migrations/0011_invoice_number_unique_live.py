"""ENC-009 (a2), RN-M09-11: el número de factura és únic per proveïdor només entre les despeses
vives. Una pagada es corregeix anul·lant-la i tornant a registrar la mateixa factura."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("expenses", "0010_masking_not_needed"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="expense",
            name="expense_invoice_number_unique_per_supplier",
        ),
        migrations.AddConstraint(
            model_name="expense",
            constraint=models.UniqueConstraint(
                condition=~models.Q(invoice_number="") & ~models.Q(status="annulled"),
                fields=("supplier", "invoice_number"),
                name="expense_invoice_number_unique_per_supplier",
            ),
        ),
    ]
