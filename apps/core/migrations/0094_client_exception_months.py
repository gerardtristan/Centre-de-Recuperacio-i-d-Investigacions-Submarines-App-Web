"""T-M07-42 (decisió 110, P-710 provisional): l'ajust `website.client_exception_months` (12
d'inici, d'1 a 36) i la cel·la de l'administrador per canviar-lo (AJ07-13), amb una versió nova
de la matriu (060). L'interruptor `website.client_exception_enabled` continua apagat i sense
permís. Va al nucli com la 0086: cap migració del 07 en aquest torn. Una migració no importa el
catàleg: còpia fixa."""

from django.db import migrations
from django.db.models import Max

KEY = "website.client_exception_months"
CELLS = {"settings.edit.website.client_exception_months": {"administrator": "all"}}
NOTE = "Web pública: mesos de l'excepció de client per a qui no és soci (T-M07-42; P-710)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "website",
            "value_type": "integer",
            "initial_value": 12,
            "min_value": 1,
            "max_value": 36,
        },
    )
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
    # L'ajust només si no té cap versió: l'historial d'un valor canviat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        for cell in version.diff:
            RolePermission.objects.filter(
                permission_code=cell["permission"], role__code=cell["role"]
            ).delete()
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0093_dashboard_weekly_max_weeks_permission")]

    operations = [migrations.RunPython(load, unload)]
