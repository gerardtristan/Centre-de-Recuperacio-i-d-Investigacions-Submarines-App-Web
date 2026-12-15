"""Permisos per editar dos ajustos de socis (T-DX-229; auditoria de disseny P-989 i P-993, opció A):
el text de «Les meves factures» sobre el rebut de la quota (AJ01-13: Secretaria i Administrador) i
l'interruptor que no deixa passar a ple dret un soci exempt de quota per edat (AJ01-14:
Administrador i Tresorer), amb l'apartat de socis. Una versió nova de la matriu (060). Patró de la
0096. Els ajustos els crea `members/0029`."""

from django.db import migrations
from django.db.models import Max

CELLS = {
    "settings.edit.members.invoices_receipt_notice": {
        "secretary": "all",
        "administrator": "all",
    },
    "settings.edit.members.exempt_full_rights_blocked": {
        "administrator": "all",
        "treasurer": "all",
    },
}
NOTE = "Socis: text del rebut a «Les meves factures» (P-989) i ple dret d'un soci exempt (P-993)."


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
    dependencies = [("core", "0101_importbatch_kind_certifications")]

    operations = [migrations.RunPython(load, unload)]
