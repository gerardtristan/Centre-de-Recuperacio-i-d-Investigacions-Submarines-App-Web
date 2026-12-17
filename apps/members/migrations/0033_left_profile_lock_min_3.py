"""P-1002 (resposta del propietari del 17/12/2026): les dades del perfil d'un exsoci queden
bloquejades 3 anys per defecte, configurable de 3 a 6 (mai menys del termini de la P-941 A)."""

from django.db import migrations

KEY = "members.left_profile_lock_years"


def to_3(apps, schema_editor):
    apps.get_model("core", "Setting").objects.filter(key=KEY).update(min_value=3)


def to_1(apps, schema_editor):
    apps.get_model("core", "Setting").objects.filter(key=KEY).update(min_value=1)


class Migration(migrations.Migration):
    dependencies = [("members", "0032_left_profile_settings")]

    operations = [migrations.RunPython(to_3, to_1)]
