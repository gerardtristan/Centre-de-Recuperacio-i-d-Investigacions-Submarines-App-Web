"""T-M07-05 (D2, P-772): la portada pública a `/` per a qui no té sessió, darrere d'un interruptor
apagat; mentre és apagat, `/` continua portant a l'entrada de l'àrea del soci. L'encén només
l'administrador (`settings.edit.website.public_home_enabled`, `core/0089`)."""

from django.db import migrations

KEY = "website.public_home_enabled"


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    Setting.objects.get_or_create(
        key=KEY, defaults={"module": "website", "value_type": "boolean", "initial_value": False}
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [("website", "0028_news_page_size")]

    operations = [migrations.RunPython(load, unload)]
