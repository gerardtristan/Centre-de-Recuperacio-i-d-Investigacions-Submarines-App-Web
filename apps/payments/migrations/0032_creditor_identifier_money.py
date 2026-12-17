"""Decisió 121, modificada el 17/12/2026 (T-DX-271): l'identificador de creditor és un valor de
diners (RN-AJ-04): nota obligatòria, data d'entrada en vigor (`setting_money_is_effective_dated`)
i avís al tresorer i a la junta en cada canvi."""

from django.db import migrations
from django.utils import timezone

KEY = "payments.sepa_creditor_identifier"


def to_money(apps, schema_editor):
    setting = apps.get_model("core", "Setting").objects.filter(key=KEY).first()
    if setting is None:
        return
    # Amb data d'entrada en vigor, una versió sense data deixa de comptar (RN-AJ-01): el valor
    # vigent es torna a desar, en vigor des del dia que es va desar. L'historial no es toca.
    latest = setting.versions.order_by("-changed_at", "-id").first()
    if latest is not None and latest.effective_from is None:
        setting.versions.create(
            value=latest.value,
            effective_from=timezone.localdate(latest.changed_at),
            changed_by_id=latest.changed_by_id,
            previous_value=latest.value,
            note="Migració payments/0032: el valor vigent passa a tenir data (decisió 121).",
        )
    setting.affects_money = setting.effective_dated = True
    setting.save(update_fields=["affects_money", "effective_dated"])


def to_plain(apps, schema_editor):
    """Sense data, val l'últim valor desat, que és el mateix que el vigent si no n'hi ha cap de
    programat per a més endavant."""
    apps.get_model("core", "Setting").objects.filter(key=KEY).update(
        affects_money=False, effective_dated=False
    )


class Migration(migrations.Migration):
    dependencies = [("payments", "0031_sepa_creditor_identifier_setting")]

    operations = [migrations.RunPython(to_money, to_plain)]
