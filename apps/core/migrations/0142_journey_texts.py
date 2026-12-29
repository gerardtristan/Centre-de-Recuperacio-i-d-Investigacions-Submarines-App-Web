"""ENC-172: els textos de les etapes de «Com va», un ajust de text buit (el text per defecte del
codi) per etapa, a les àrees de socis i de llicències. No toca cap permís: les àrees ja els tenen
(`core/0050` i `core/0117`). Patró de la 0051."""

from django.db import migrations

KEYS = [
    "texts-members.recorregut-alta-enviada",
    "texts-members.recorregut-alta-revisada",
    "texts-members.recorregut-alta-rebutjada",
    "texts-members.recorregut-alta-quota",
    "texts-members.recorregut-alta-carnet",
    "texts-licences.recorregut-demanada",
    "texts-licences.recorregut-pagada",
    "texts-licences.recorregut-tramitada",
    "texts-licences.recorregut-activa",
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
    dependencies = [("core", "0141_destroyed_undo_exclusion_reasons")]

    operations = [migrations.RunPython(load, unload)]
