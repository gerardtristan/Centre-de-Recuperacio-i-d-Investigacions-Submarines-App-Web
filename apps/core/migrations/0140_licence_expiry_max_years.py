"""Decisió 137 (P-1285 B; RN-M06-14; VC-86 i AJ06-8): l'ajust `licences.expiry_max_years` (10), amb
el seu permís, de l'Administrador. Una versió nova de la matriu (060); patró de la 0139."""

from django.db import migrations
from django.db.models import Max

KEY = "licences.expiry_max_years"
CODE = f"settings.edit.{KEY}"
NOTE = "Ajustos de llicències: màxim d'anys de la caducitat que s'escriu (ENC-179; AJ06-8)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "licences",
            "value_type": "integer",
            "initial_value": 10,
            "min_value": 2,
            "max_value": 30,
        },
    )
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    _cell, created = apps.get_model("core", "RolePermission").objects.get_or_create(
        role=apps.get_model("core", "Role").objects.get(code="administrator"),
        permission_code=CODE,
        defaults={"scope": "all"},
    )
    if created:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        diff = [{"role": "administrator", "permission": CODE, "before": None, "after": "all"}]
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    # L'ajust només si no té cap versió: l'historial d'un valor canviat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()
    versions = apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE)
    if versions.exists():
        apps.get_model("core", "RolePermission").objects.filter(
            role__code="administrator", permission_code=CODE
        ).delete()
        versions.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0139_invite_new_users")]

    operations = [migrations.RunPython(load, unload)]
