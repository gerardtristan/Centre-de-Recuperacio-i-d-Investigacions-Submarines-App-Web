"""Decisió 110 (respostes provisionals del propietari del 06/12/2026; confirma la junta):

- T-M07-41 (P-574): el text per defecte de l'avís de YouTube (`website.youtube_notice`) passa a ser
  el nou. Només canvia si encara és el de la `0018` i ningú no l'ha editat (sense versions); cap
  enrere, el mateix al revés. `website.youtube_enabled` continua apagat.
- T-M07-40 (P-41): `website.unknown_author`, l'autor que es registra quan no se sap (el crèdit és
  «Foto: C.R.I.S.»). El permís per editar-lo (`settings.edit.website.unknown_author`) és del
  catàleg del nucli (P-842): fins llavors, ningú no el canvia des de l'app."""

from django.db import migrations

KEY = "website.youtube_notice"
OLD = "En prémer, es carrega YouTube (Google)"
NEW = (
    "En prémer, es carrega el vídeo des de YouTube (Google), que pot desar galetes i saber que "
    "l'has vist."
)
UNKNOWN_AUTHOR = {
    "value_type": "text",
    "initial_value": "C.R.I.S.",
    "max_length": 120,  # el mateix que l'autor d'una foto del 02 (EnvironmentalPhoto.author)
}


def _swap(apps, old, new):
    Setting = apps.get_model("core", "Setting")
    Setting.objects.filter(key=KEY, initial_value=old, versions__isnull=True).update(
        initial_value=new
    )


def forward(apps, schema_editor):
    _swap(apps, OLD, NEW)
    Setting = apps.get_model("core", "Setting")
    Setting.objects.get_or_create(
        key="website.unknown_author", defaults={"module": "website", **UNKNOWN_AUTHOR}
    )


def backward(apps, schema_editor):
    """L'ajust de l'autor es queda: un valor canviat té historial."""
    _swap(apps, NEW, OLD)


class Migration(migrations.Migration):
    dependencies = [("website", "0033_menu_activitats_ancores")]

    operations = [migrations.RunPython(forward, backward)]
