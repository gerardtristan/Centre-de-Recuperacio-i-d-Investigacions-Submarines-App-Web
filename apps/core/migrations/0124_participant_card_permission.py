"""P-1137 C (decisió 131): el permís AC32, la fitxa resumida d'un participant (catàleg:
`activities.participant_card.view`): l'instructor, a les seves sessions; el responsable de cursos i
sortides, «Sí». Una versió nova de la matriu (060), amb el patró de la 0112."""

from django.db import migrations
from django.db.models import Max

CODE = "activities.participant_card.view"
ROLES = {"instructor": "own_sessions", "courses_manager": "all"}
NOTE = "Fitxa resumida d'un participant, sense dades de contacte (P-1137; AC32)."


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for role, scope in ROLES.items():
        _cell, created = RolePermission.objects.get_or_create(
            role=Role.objects.get(code=role), permission_code=CODE, defaults={"scope": scope}
        )
        if created:
            diff.append({"role": role, "permission": CODE, "before": None, "after": scope})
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
    dependencies = [("core", "0123_leave_requests_permission")]

    operations = [migrations.RunPython(load, unload)]
