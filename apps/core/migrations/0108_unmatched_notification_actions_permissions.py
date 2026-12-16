"""P-935 A (decisió 120, provisional; T-DX-266): les cel·les de l'interruptor que deixa lligar o
descartar una notificació del proveïdor sense intent (catàleg: AJ5b-16), el Tresorer i
l'Administrador, com el de la P0-5 (AJ5b-13). Una versió nova de la matriu (060), amb el patró de
la 0105. L'ajust el crea `payments/0032`."""

from django.db import migrations
from django.db.models import Max

CODE = "settings.edit.payments.unmatched_notification_actions_enabled"
ROLES = ("treasurer", "administrator")
NOTE = "Pagaments: lligar o descartar una notificació sense intent (P-935, decisió 120)."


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
    # shortcut: depèn de la 0106 només per provar-la; abans de pujar-la, de la 0107 del PILOT.
    dependencies = [("core", "0106_third_party_notice_text")]

    operations = [migrations.RunPython(load, unload)]
