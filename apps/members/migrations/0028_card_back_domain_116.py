"""T-M00-17 (decisió 116): el text del darrere del carnet (`members.card_back_text`, VC-03) passa de
cris@cris.es a cris@cris1954.cat, només si ningú no l'ha editat (sense cap versió i amb el valor
inicial antic de `members/0022`). Un valor editat pel club no es toca."""

from django.db import migrations

KEY = "members.card_back_text"
OLD = "Carnet personal i intransferible. Si el trobes, escriu a cris@cris.es."
NEW = "Carnet personal i intransferible. Si el trobes, escriu a cris@cris1954.cat."


def _replace(apps, old, new):
    apps.get_model("core", "Setting").objects.filter(
        key=KEY, initial_value=old, versions__isnull=True
    ).update(initial_value=new)


def load(apps, schema_editor):
    _replace(apps, OLD, NEW)


def unload(apps, schema_editor):
    _replace(apps, NEW, OLD)


class Migration(migrations.Migration):
    dependencies = [("members", "0027_people_search_per_hour")]

    operations = [migrations.RunPython(load, unload)]
