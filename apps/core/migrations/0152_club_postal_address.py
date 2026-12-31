"""ENC-182 (b) (P-1398 B, decisió 142; VC-98): l'ajust «Adreça postal del club», que neix buit, i el
seu permís AJ01-24, de la secretaria i l'administrador. És a «Ajustos de socis», l'apartat que la
secretaria ja veu. Una versió nova de la matriu (060); patró de la 0151."""

from django.db import migrations
from django.db.models import Max

KEY = "core.club_postal_address"
CODE = f"settings.edit.{KEY}"
EDITORS = ("administrator", "secretary")
NOTE = "Adreça postal del club, a les signatures de correu (ENC-182; AJ01-24)."


def load(apps, schema_editor):
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "members", "value_type": "text", "initial_value": "", "max_length": 120,
        },
    )  # fmt: skip
    diff = []
    for role in apps.get_model("core", "Role").objects.filter(code__in=EDITORS).order_by("code"):
        _cell, created = apps.get_model("core", "RolePermission").objects.get_or_create(
            role=role, permission_code=CODE, defaults={"scope": "all"}
        )
        if created:
            diff.append({"role": role.code, "permission": CODE, "before": None, "after": "all"})
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    # L'ajust es queda: un valor canviat té historial.
    versions = apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE)
    if versions.exists():
        apps.get_model("core", "RolePermission").objects.filter(permission_code=CODE).delete()
        versions.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0151_wave_7_settings")]

    operations = [migrations.RunPython(load, unload)]
