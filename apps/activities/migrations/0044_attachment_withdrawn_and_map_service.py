"""ENC-078 (decisió 131). P-1133 C (RN-M02-68): la data en què es retira un adjunt d'una sortida.
P-1119 B (RN-M02-63): l'ajust VC-76, `activities.map_service_url`, l'adreça del servei de mapes
d'«Obre al mapa», amb els marcadors {latitud} i {longitud}. Comença amb OpenStreetMap, com fins ara.
El permís per editar-lo és AJ02-30 (`core/0127`)."""

from django.db import migrations, models

KEY = "activities.map_service_url"
OPENSTREETMAP = (
    "https://www.openstreetmap.org/?mlat={latitud}&mlon={longitud}#map=14/{latitud}/{longitud}"
)


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "activities",
            "value_type": "url",
            "initial_value": OPENSTREETMAP,
            "max_length": 300,
        },
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [("activities", "0043_leave_request")]

    operations = [
        migrations.AddField(
            model_name="researchdocument",
            name="withdrawn_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="retirat el"),
        ),
        migrations.RunPython(load, unload),
    ]
