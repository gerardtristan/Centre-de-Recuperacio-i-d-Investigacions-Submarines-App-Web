"""ENC-018 (T-M00-08): els ajustos buits (el text per defecte del codi, `email_texts.py`) dels
correus de les activitats, a l'àrea `texts-activities` (permís a `core/0117`). Una migració no
importa el codi de l'app: còpia fixa de les claus."""

from django.db import migrations

AREA = "texts-activities"
NAMES = [
    "recordatori-activitat",
    "resultat-curs-apte",
    "resultat-curs-no-apte",
    "certificat-emes",
    "reforc-confirmat-amb-preu",
    "reforc-confirmat-sense-cost",
    "confirmacio-inscripcio",
    "termini-pagament",
    "oferta-placa",
    "cancellacio-activitat",
    "cancellacio-inscripcio",
    "canvi-programa",
    "canvi-programa-cancellada",
    "missatge-activitat",
]


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for name in NAMES:
        Setting.objects.get_or_create(
            key=f"{AREA}.{name}",
            defaults={
                "module": AREA,
                "value_type": "text",
                "initial_value": "",
                "max_length": 5000,
            },
        )


def unload(apps, schema_editor):
    # Només els que no tenen cap versió: l'historial d'un text editat no s'esborra mai.
    keys = [f"{AREA}.{name}" for name in NAMES]
    apps.get_model("core", "Setting").objects.filter(key__in=keys, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0036_member_cancel_deadline"),
        ("core", "0117_text_area_permissions"),
    ]

    operations = [migrations.RunPython(load, unload)]
