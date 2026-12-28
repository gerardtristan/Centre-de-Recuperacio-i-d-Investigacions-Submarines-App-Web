"""ENC-138 (decisió 134; RN-M01-109): qui no és soci té llistat i fitxa. La secretaria hi entra (P24,
`members.non_members.view`) i neix P25 (`members.users.contact`), el telèfon i l'adreça: la
secretaria i l'administrador, «Sí»; el responsable de cursos i sortides, «les seves activitats».
Una versió nova de la matriu (060), amb el patró de la 0124: només es creen les cel·les que no hi
són, i una que algú ja ha posat a l'editor es deixa com és."""

from django.db import migrations
from django.db.models import Max

CELLS = (
    ("secretary", "members.non_members.view", "all"),
    ("secretary", "members.users.contact", "all"),
    ("courses_manager", "members.users.contact", "own_activities"),
    ("administrator", "members.users.contact", "all"),
)
NOTE = "No socis: la secretaria té el llistat i la fitxa (P24), i el telèfon i l'adreça (P25, ENC-138)."


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for role, code, scope in CELLS:
        _cell, created = RolePermission.objects.get_or_create(
            role=Role.objects.get(code=role), permission_code=code, defaults={"scope": scope}
        )
        if created:
            diff.append({"role": role, "permission": code, "before": None, "after": scope})
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    """Només les cel·les que va crear `load` (les del `diff` de la seva versió de la matriu), i
    només si continuen com les va deixar."""
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        for cell in version.diff:
            RolePermission.objects.filter(
                permission_code=cell["permission"], role__code=cell["role"], scope=cell["after"]
            ).delete()
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0136_club_calendar")]

    operations = [migrations.RunPython(load, unload)]
