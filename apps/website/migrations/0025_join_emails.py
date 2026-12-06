"""T-M07-35 (108, C.4): la benvinguda i el seguiment per fer-se soci, apagats (P-770, D2), els
dies del seguiment i l'esdeveniment que evita repetir-lo."""

from django.db import migrations, models

SETTINGS = {
    "website.join_emails_enabled": {"value_type": "boolean", "initial_value": False},
    # 0 = cap seguiment.
    "website.join_followup_days": {
        "value_type": "integer",
        "initial_value": 7,
        "min_value": 0,
        "max_value": 90,
    },
}


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for key, fields in SETTINGS.items():
        Setting.objects.get_or_create(key=key, defaults={"module": "website", **fields})


def unload(apps, schema_editor):
    apps.get_model("core", "Setting").objects.filter(
        key__in=SETTINGS, versions__isnull=True
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("website", "0024_newsletter_unsubscribe")]

    operations = [
        migrations.AlterField(
            model_name="newsletterevent",
            name="kind",
            field=models.CharField(
                choices=[
                    ("requested", "Demanada"),
                    ("confirmed", "Confirmada"),
                    ("unsubscribed", "Baixa"),
                    ("client", "Alta per l'excepció de client"),
                    ("preference", "Canvi de preferència"),
                    ("followup", "Seguiment per fer-se soci"),
                ],
                max_length=20,
                verbose_name="tipus",
            ),
        ),
        migrations.RunPython(load, unload),
    ]
