"""ENC-017 (P-333 A, oberta): les cel·les de l'interruptor que deixa corregir un pagament
registrat a mà (catàleg: AJ5b-17), el Tresorer i l'Administrador, com el de la P-935 (AJ5b-16,
`core/0109`). Una versió nova de la matriu (060). L'ajust el crea `payments/0034`."""

from django.db import migrations
from django.db.models import Max

CODE = "settings.edit.payments.manual_payment_correction_enabled"
ROLES = ("treasurer", "administrator")
NOTE = "Pagaments: corregir un pagament registrat a mà (ENC-017, P-333)."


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
    dependencies = [("core", "0115_notices")]

    operations = [migrations.RunPython(load, unload)]
