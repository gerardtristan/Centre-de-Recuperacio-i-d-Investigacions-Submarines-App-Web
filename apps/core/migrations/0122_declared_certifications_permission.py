"""P-1117 C (decisió 131; RN-M02-66; VC-74): el permís AJ02-29, editar si els socis poden declarar
titulacions (catàleg: `settings.edit.activities.declared_certifications_enabled`):
l'Administrador, «Sí»; els altres rols, cap d'inici. Una versió nova de la matriu (060), amb el
patró de la 0112."""

from django.db import migrations
from django.db.models import Max

CODE = "settings.edit.activities.declared_certifications_enabled"
ROLES = ("administrator",)
NOTE = "Ajustos d'activitats: els socis poden declarar titulacions (P-1117; AJ02-29)."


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
    dependencies = [("core", "0118_remove_refund_propose_permission")]

    operations = [migrations.RunPython(load, unload)]
