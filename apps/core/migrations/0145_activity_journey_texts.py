"""ENC-172, segona part: els textos de les etapes de «Com va» d'un curs i d'una activitat, un ajust
de text buit (el text per defecte del codi) per etapa, a l'àrea d'activitats, que ja té els seus
permisos (`core/0117`). Patró de la 0142."""

from django.db import migrations

KEYS = [
    "texts-activities.recorregut-curs-inscripcio",
    "texts-activities.recorregut-curs-pagament",
    "texts-activities.recorregut-curs-classes",
    "texts-activities.recorregut-curs-avaluacio",
    "texts-activities.recorregut-curs-homologacio",
    "texts-activities.recorregut-curs-titulacio",
    "texts-activities.recorregut-activitat-inscripcio",
    "texts-activities.recorregut-activitat-pagament",
    "texts-activities.recorregut-activitat-material",
    "texts-activities.recorregut-activitat-dia",
    "texts-activities.recorregut-activitat-feta",
]


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for key in KEYS:
        Setting.objects.get_or_create(
            key=key,
            defaults={
                "module": key.split(".")[0],
                "value_type": "text",
                "initial_value": "",
                "max_length": 300,
            },
        )


def unload(apps, schema_editor):
    # Només els que no tenen cap versió: l'historial d'un text editat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key__in=KEYS, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0144_comment_file_types")]

    operations = [migrations.RunPython(load, unload)]
