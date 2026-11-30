"""T-M07-05 (D2, P-772): només l'administrador encén la portada pública
(`website.public_home_enabled`, AJ07-12). Una versió nova de la matriu (060). Còpia fixa: una
migració no importa el catàleg."""

from django.db import migrations
from django.db.models import Max

CODE = "settings.edit.website.public_home_enabled"
ROLE = "administrator"
NOTE = "Web pública: l'administrador encén la portada pública (T-M07-05, P-772)."


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    _cell, created = RolePermission.objects.get_or_create(
        role=Role.objects.get(code=ROLE), permission_code=CODE, defaults={"scope": "all"}
    )
    if created:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        diff = [{"role": ROLE, "permission": CODE, "before": None, "after": "all"}]
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    """Només la cel·la que va crear `load`."""
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    RolePermission = apps.get_model("core", "RolePermission")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        RolePermission.objects.filter(permission_code=CODE, role__code=ROLE).delete()
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0088_website_publish_and_patterns")]

    operations = [migrations.RunPython(load, unload)]
