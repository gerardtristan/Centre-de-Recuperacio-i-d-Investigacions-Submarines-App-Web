"""Revisió de la T-M08-11b (P-833): el màxim de `dashboard.weekly_max_weeks` passa de 53 a 54.
Comptades de dilluns a dilluns, un any de traspàs que comença en diumenge (2040) té 54 setmanes, i
els darrers 12 mesos, 53 o 54: amb 54, l'administrador pot fer que cap període d'un any no passi a
mesos. Desfer-la torna a 53 només si el valor desat no hi passa."""

from django.db import migrations

KEY = "dashboard.weekly_max_weeks"


def _set_max(apps, value):
    apps.get_model("core", "Setting").objects.filter(key=KEY).update(max_value=value)


def load(apps, schema_editor):
    _set_max(apps, 54)


def unload(apps, schema_editor):
    versions = apps.get_model("core", "SettingVersion").objects.filter(setting__key=KEY)
    if not versions.filter(value=54).exists():
        _set_max(apps, 53)


class Migration(migrations.Migration):
    dependencies = [("dashboard", "0005_weekly_max_weeks")]

    operations = [migrations.RunPython(load, unload)]
