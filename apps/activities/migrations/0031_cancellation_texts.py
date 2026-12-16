"""P-988 (decisió 117; P1-5 de l'auditoria del disseny): un text de la política de cancel·lació
per tipus d'activitat (`activities.cancellation_text.<tipus>`), editable a «Ajustos». Buit
d'inici: la fitxa no en mostra cap. El text no pot contradir les regles de devolució del pla.
El permís és un de sol per a la família (`settings.edit.activities.cancellation_text`, al
catàleg, sense cap cel·la: P-992). Còpia fixa dels tipus (`Activity.Kind`)."""

from django.db import migrations

KINDS = ("course", "outing")


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for kind in KINDS:
        Setting.objects.get_or_create(
            key=f"activities.cancellation_text.{kind}",
            defaults={"module": "activities", "value_type": "text", "initial_value": "",
                      "max_length": 500},
        )  # fmt: skip


def unload(apps, schema_editor):
    """Els ajustos es queden: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [("activities", "0030_certification_import_batch")]

    operations = [migrations.RunPython(load, unload)]
