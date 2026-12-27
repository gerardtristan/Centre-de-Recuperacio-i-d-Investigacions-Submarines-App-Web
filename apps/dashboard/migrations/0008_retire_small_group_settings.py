"""ENC-128 (decisió 134, resposta 1; RN-M08-02): el dashboard mostra les xifres exactes, i els
ajustos `dashboard.min_group_size` (0002) i `dashboard.total_rounding_step` (0007) es retiren.
Els seus permisos surten del catàleg i de la matriu a la `core/0131`.

Un ajust que ningú no ha canviat s'esborra: el seu valor era l'inicial, i desfer la migració el
torna a crear igual. Un que té canvis no es pot esborrar, perquè el seu historial només admet
files noves (disparadors de la `core/0013`): la fila es queda amb l'historial, fora de l'apartat
«Dashboard» dels ajustos, i desfer la migració l'hi torna amb el valor que tenia."""

from django.db import migrations

SECTION = "dashboard"
RETIRED = "retired"  # cap apartat d'ajustos: no surt a cap pantalla ni el llegeix ningú
# clau: (valor inicial, mínim, màxim), com els van crear la 0002 i la 0007
SETTINGS = {"dashboard.min_group_size": (3, 2, 10), "dashboard.total_rounding_step": (5, 1, 100)}


def retire(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    SettingVersion = apps.get_model("core", "SettingVersion")
    for setting in Setting.objects.filter(key__in=SETTINGS):
        if SettingVersion.objects.filter(setting=setting).exists():
            Setting.objects.filter(pk=setting.pk).update(module=RETIRED)
        else:
            setting.delete()


def restore(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for key, (initial, low, high) in SETTINGS.items():
        if not Setting.objects.filter(key=key).update(module=SECTION):
            Setting.objects.create(
                key=key,
                module=SECTION,
                value_type="integer",
                initial_value=initial,
                min_value=low,
                max_value=high,
            )


class Migration(migrations.Migration):
    dependencies = [("dashboard", "0007_total_rounding_step")]

    operations = [migrations.RunPython(retire, restore)]
