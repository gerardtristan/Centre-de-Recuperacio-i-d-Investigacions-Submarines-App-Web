"""R18-10 (P-1106; RN-M02-67; VC-73): el permís AJ02-28, editar els dies abans de l'inici fins als
quals el soci cancel·la una inscripció pagada (catàleg:
`settings.edit.activities.member_cancel_deadline_days`): l'Administrador, «Sí»; els altres rols,
cap d'inici (qui té «Sí» a l'apartat d'activitats ho pot rebre a l'editor de la matriu). Una
versió nova de la matriu (060), amb el patró de la 0111."""

from django.db import migrations
from django.db.models import Max

CODE = "settings.edit.activities.member_cancel_deadline_days"
ROLES = ("administrator",)
NOTE = "Ajustos d'activitats: dies per cancel·lar una inscripció pagada, el soci (P-1106; AJ02-28)."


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
    dependencies = [("core", "0111_requirements_accept_permission")]

    operations = [migrations.RunPython(load, unload)]
