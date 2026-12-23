"""P-302, opció B (decisió 131): qui edita els dies de l'avís previ del cobrament amb la targeta
guardada, el Tresorer i l'Administrador (115), amb una versió nova de la matriu (060). L'ajust el
crea `payments/0038`. Patró de la 0044."""

from django.db import migrations
from django.db.models import Max

CODE = "settings.edit.payments.saved_card_notice_days"
NOTE = "Ajustos de pagaments: els dies de l'avís previ del cobrament amb la targeta guardada."
ROLES = ("treasurer", "administrator")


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
    apps.get_model("core", "RolePermission").objects.filter(permission_code=CODE).delete()
    apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0118_remove_refund_propose_permission"),
        ("payments", "0038_saved_card_prenotice"),
    ]

    operations = [migrations.RunPython(load, unload)]
