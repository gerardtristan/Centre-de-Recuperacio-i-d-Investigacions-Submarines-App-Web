"""T-M07-33 (108, C.5; P-622 B i P-428): la preferència triada a la pàgina de baixa del butlletí,
l'esdeveniment del canvi i l'ajust amb les alternatives (una per línia; opció per defecte A de la
P-428, [A validar: junta]). Les alternatives no fan falta per donar-se de baixa."""

from django.db import migrations, models

SETTINGS = {
    "website.newsletter_alternatives": {
        "value_type": "text",
        "initial_value": "Només les sortides i els cursos\nUn resum al mes",
        "max_length": 500,
    },
}


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for key, fields in SETTINGS.items():
        Setting.objects.get_or_create(key=key, defaults={"module": "website", **fields})


def unload(apps, schema_editor):
    """Els ajustos es queden: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [("website", "0023_page_templates"), ("core", "0013_business_settings")]

    operations = [
        migrations.AddField(
            model_name="newslettersubscription",
            name="preference",
            field=models.CharField(blank=True, max_length=200, verbose_name="preferència"),
        ),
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
                ],
                max_length=20,
                verbose_name="tipus",
            ),
        ),
        migrations.RunPython(load, unload),
    ]
