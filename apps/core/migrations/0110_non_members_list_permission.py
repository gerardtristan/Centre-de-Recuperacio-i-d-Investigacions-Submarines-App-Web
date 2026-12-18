"""R18-12 (P-1108; RN-M01-109; decisió 126): el permís del llistat de només lectura de les persones
sense fitxa de soci (catàleg: `members.non_members.view`, referència P24; el pla l'anomena P23,
que ja és la dels terminis), amb la configuració inicial del pla: el Tresorer i l'Administrador. Una
versió nova de la matriu (060), amb el patró de la 0109. Editable des de la matriu."""

from django.db import migrations
from django.db.models import Max

CODE = "members.non_members.view"
ROLES = ("treasurer", "administrator")
NOTE = "Socis: llistat de persones sense fitxa de soci, només lectura (P-1108, decisió 126; P24)."


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for role in ROLES:
        _cell, created = RolePermission.objects.get_or_create(
            role=Role.objects.get(code=role), permission_code=CODE, defaults={"scope": "all"}
        )
        if created:
            diff.append({"role": role, "permission": CODE, "before": None, "after": "all"})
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
    dependencies = [("core", "0109_unmatched_notification_actions_permissions")]

    operations = [migrations.RunPython(load, unload)]
