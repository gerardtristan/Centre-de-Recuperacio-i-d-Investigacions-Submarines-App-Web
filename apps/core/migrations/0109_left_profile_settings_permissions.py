"""Permisos per editar els dos ajustos de les dades del perfil després de la baixa (T-DX-267;
P-941, opció A; decisió 120): els anys bloquejades (AJ01-19) i l'interruptor de l'anonimització
(AJ01-20), només l'Administrador [A validar: junta]. Una versió nova de la matriu (060). Patró de
la 0102. Els ajustos els crea `members/0032`."""

from django.db import migrations
from django.db.models import Max

CELLS = {
    "settings.edit.members.left_profile_lock_years": {"administrator": "all"},
    "settings.edit.members.left_profile_anonymise_enabled": {"administrator": "all"},
}
NOTE = "Socis: dades del perfil bloquejades després de la baixa i anonimitzades (P-941)."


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
    dependencies = [
        # shortcut: depèn de la 0106 només per provar-la; abans de pujar-la, de la 0108 de la T-DX-266.
        ("core", "0106_third_party_notice_text"),
    ]

    operations = [migrations.RunPython(load, unload)]
