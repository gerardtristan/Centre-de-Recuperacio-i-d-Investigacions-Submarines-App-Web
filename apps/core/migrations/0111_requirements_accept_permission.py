"""R18-08 (P-1104; RN-M02-65; decisió 126): el permís AC30 «Acceptar els requisits que falten a un
participant, amb motiu» (catàleg: `activities.requirements.accept`), amb la configuració inicial del
pla: el responsable de cursos i sortides i l'Administrador. Una versió nova de la matriu (060), amb
el patró de la 0110. Editable des de la matriu."""

from django.db import migrations
from django.db.models import Max

CODE = "activities.requirements.accept"
ROLES = ("courses_manager", "administrator")
NOTE = "Activitats: acceptar els requisits que falten a un participant, amb motiu (P-1104; AC30)."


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
    dependencies = [("core", "0110_non_members_list_permission")]

    operations = [migrations.RunPython(load, unload)]
