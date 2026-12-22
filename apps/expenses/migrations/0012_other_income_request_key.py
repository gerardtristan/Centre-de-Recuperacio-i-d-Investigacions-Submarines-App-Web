from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("expenses", "0011_invoice_number_unique_live"),
    ]

    operations = [
        migrations.AddField(
            model_name="otherincome",
            name="request_key",
            field=models.UUIDField(
                blank=True,
                editable=False,
                null=True,
                unique=True,
                verbose_name="clau del formulari",
            ),
        ),
    ]
