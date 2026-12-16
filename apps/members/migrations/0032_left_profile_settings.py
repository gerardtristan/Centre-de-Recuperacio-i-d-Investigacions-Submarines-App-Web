"""T-DX-267 (P-941, opció A; decisió 120): dos ajustos de l'apartat «Socis».

- `members.left_profile_lock_years` (enter, 3, d'1 a 6): anys que les dades del perfil d'un
  exsoci queden bloquejades després de la baixa. 3 és el termini de prescripció de les
  reclamacions de quotes (CCCat, art. 121-21) i de les infraccions més greus (LOPDGDD, art. 72);
  el rang va de l'opció C (1 any) a la B (6, com els registres econòmics) del tauler [A validar].
- `members.left_profile_anonymise_enabled` (interruptor, apagat): encès, la tasca diària
  anonimitza els exsocis amb el termini vençut. RGPD i irreversible (D2): no s'encén a producció.

Els permisos, `core/0109`."""

from django.db import migrations

SETTINGS = {
    "members.left_profile_lock_years": {
        "value_type": "integer", "initial_value": 3, "min_value": 1, "max_value": 6,
    },
    "members.left_profile_anonymise_enabled": {"value_type": "boolean", "initial_value": False},
}  # fmt: skip


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for key, fields in SETTINGS.items():
        Setting.objects.get_or_create(key=key, defaults={"module": "members", **fields})


def unload(apps, schema_editor):
    """Els ajustos es queden: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0109_left_profile_settings_permissions"),
        ("members", "0031_physical_card_order"),
    ]

    operations = [migrations.RunPython(load, unload)]
