"""Permís per editar l'ajust `members.people_search_per_hour` (P-895, decisió 113; T-M02-62):
l'Administrador (AJ01-12), amb l'apartat de socis. Una versió nova de la matriu (060). Patró de la
0095. L'ajust el crea `members/0027`."""

from django.db import migrations
from django.db.models import Max

CELLS = {"settings.edit.members.people_search_per_hour": {"administrator": "all"}}
NOTE = "Socis: màxim de cerques de persones per compte i per hora (P-895, decisió 113)."


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for code, cells in CELLS.items():
        for role, scope in cells.items():
            _cell, created = RolePermission.objects.get_or_create(
                role=Role.objects.get(code=role), permission_code=code, defaults={"scope": scope}
            )
            if created:
                diff.append({"role": role, "permission": code, "before": None, "after": scope})
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    """Només les cel·les que va crear `load` (les del `diff` de la seva versió de la matriu)."""
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        for cell in version.diff:
            RolePermission.objects.filter(
                permission_code=cell["permission"], role__code=cell["role"]
            ).delete()
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0095_dashboard_total_rounding_step_permission")]

    operations = [migrations.RunPython(load, unload)]
