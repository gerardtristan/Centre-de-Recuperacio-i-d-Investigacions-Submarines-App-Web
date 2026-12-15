"""Decisió 115 (P-486, P-620 A, P-623): conservació dels missatges de contacte. `anonymised_at`,
l'ajust nou `website.contact_blocked_months` (36 d'inici, de 0 a 36: LOPDGDD, art. 72 i 32) i
`website.contact_retention_months` de 6 a 12 mesos, només si ningú no l'ha editat (sense cap
versió i amb el valor inicial antic). El permís per editar-lo és de `core/0098`."""

from django.db import migrations, models

RETENTION = "website.contact_retention_months"
BLOCKED = "website.contact_blocked_months"
OLD, NEW = 6, 12


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    Setting.objects.get_or_create(
        key=BLOCKED,
        defaults={
            "module": "website",
            "value_type": "integer",
            "initial_value": 36,
            "min_value": 0,
            "max_value": 36,
        },
    )
    Setting.objects.filter(key=RETENTION, initial_value=OLD, versions__isnull=True).update(
        initial_value=NEW
    )


def unload(apps, schema_editor):
    # Un valor canviat té historial: l'ajust nou només s'esborra si no té cap versió.
    Setting = apps.get_model("core", "Setting")
    Setting.objects.filter(key=BLOCKED, versions__isnull=True).delete()
    Setting.objects.filter(key=RETENTION, initial_value=NEW, versions__isnull=True).update(
        initial_value=OLD
    )


class Migration(migrations.Migration):
    dependencies = [("website", "0035_media_author_person")]

    operations = [
        migrations.AddField(
            model_name="contactmessage",
            name="anonymised_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="anonimitzat el"),
        ),
        migrations.RunPython(load, unload),
    ]
