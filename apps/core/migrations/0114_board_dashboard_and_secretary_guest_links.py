"""P-1122 A i P-1124 A (respostes del propietari del 19/12/2026): la Junta té DB1
(`dashboard.view`, el dashboard en lectura; DB2 no canvia) i la Secretaria té M5
(`core.guest_links.manage`, enllaços de convidat, amb el registre de sempre). Una versió nova de
la matriu (060), amb el patró de la 0112."""

from django.db import migrations
from django.db.models import Max

CELLS = (("board", "dashboard.view"), ("secretary", "core.guest_links.manage"))
NOTE = (
    "La Junta veu el dashboard (DB1, P-1122 A) i la Secretaria gestiona els enllaços de "
    "convidat (M5, P-1124 A); respostes del propietari del 19/12/2026."
)


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for role, code in CELLS:
        _cell, created = RolePermission.objects.get_or_create(
            role=Role.objects.get(code=role), permission_code=code, defaults={"scope": "all"}
        )
        if created:
            diff.append({"role": role, "permission": code, "before": None, "after": "all"})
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
    dependencies = [("core", "0113_grant_resolution_kind")]

    operations = [migrations.RunPython(load, unload)]
