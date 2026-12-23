"""P-1136 C (decisió 131; RN-M02-67): el permís AC31, respondre les baixes d'activitats que demanen
els socis (catàleg: `activities.leave_requests.decide`): els rols que avui poden cancel·lar en nom
d'un participant (AC5) i Secretaria, que continua sense AC5 (S-M02-16). Una versió nova de la matriu
(060), amb el patró de la 0112."""

from django.db import migrations
from django.db.models import Max

CODE = "activities.leave_requests.decide"
ROLES = ("courses_manager", "secretary", "treasurer", "administrator", "president")
NOTE = "Sol·licituds de baixa d'activitats: respondre-les (P-1136; AC31)."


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
    dependencies = [("core", "0122_declared_certifications_permission")]

    operations = [migrations.RunPython(load, unload)]
