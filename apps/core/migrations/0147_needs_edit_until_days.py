"""ENC-150, criteri 3 (decisió 134; RN-M03-27; VC-88 i AJ03-5): l'ajust
`equipment.needs_edit_until_days` (2 dies), amb el seu permís, del responsable de material i de
l'Administrador. Una versió nova de la matriu (060); patró de la 0140."""

from django.db import migrations
from django.db.models import Max

KEY = "equipment.needs_edit_until_days"
CODE = f"settings.edit.{KEY}"
ROLES = ("equipment_manager", "administrator")
NOTE = "Ajustos de material: fins quan el participant canvia el que va demanar (ENC-150; AJ03-5)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "equipment",
            "value_type": "integer",
            "initial_value": 2,
            "min_value": 0,
            "max_value": 30,
        },
    )
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for role in ROLES:
        _cell, created = apps.get_model("core", "RolePermission").objects.get_or_create(
            role=apps.get_model("core", "Role").objects.get(code=role),
            permission_code=CODE,
            defaults={"scope": "all"},
        )
        if created:
            diff.append({"role": role, "permission": CODE, "before": None, "after": "all"})
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    # L'ajust només si no té cap versió: l'historial d'un valor canviat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()
    versions = apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE)
    if versions.exists():
        apps.get_model("core", "RolePermission").objects.filter(
            role__code__in=ROLES, permission_code=CODE
        ).delete()
        versions.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0146_remove_material_cost_permission")]

    operations = [migrations.RunPython(load, unload)]
