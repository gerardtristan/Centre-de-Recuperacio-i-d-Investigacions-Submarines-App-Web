"""P-1267 A i MAN-64 (decisió 133): els ajustos buits dels dos textos del correu «Ja pots tornar a
pagar». El text per defecte és a `payments/email_texts.py`."""

from django.db import migrations

AREA = "texts-payments"
TEXTS = (f"{AREA}.torna-a-pagar", f"{AREA}.torna-a-pagar-altre-import")


def load(apps, schema_editor):
    for key in TEXTS:
        apps.get_model("core", "Setting").objects.get_or_create(
            key=key,
            defaults={"module": AREA, "value_type": "text", "initial_value": "",
                      "max_length": 5000},
        )  # fmt: skip


def unload(apps, schema_editor):
    """Un text que algú ha editat es queda."""
    apps.get_model("core", "Setting").objects.filter(key__in=TEXTS, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("payments", "0041_expired_reasons")]

    operations = [migrations.RunPython(load, unload)]
