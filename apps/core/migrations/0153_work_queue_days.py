"""MAN-91 (ENC-184; VC-99): l'ajust `core.work_queue_days` (14, d'1 a 90), els dies que compten com
a propers a «Per fer ara», i el seu permís AJ00-7, de l'Administrador. Una versió nova de la matriu
(060); patró de la 0151."""

from django.db import migrations
from django.db.models import Max

KEY = "core.work_queue_days"
CODE = f"settings.edit.{KEY}"
NOTE = "Ajust de la base comuna: dies propers de «Per fer ara» (MAN-91; AJ00-7)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "core",
            "value_type": "integer",
            "initial_value": 14,
            "min_value": 1,
            "max_value": 90,
        },
    )
    role = apps.get_model("core", "Role").objects.get(code="administrator")
    _cell, created = apps.get_model("core", "RolePermission").objects.get_or_create(
        role=role, permission_code=CODE, defaults={"scope": "all"}
    )
    if created:
        versions = apps.get_model("core", "PermissionMatrixVersion").objects
        last = versions.aggregate(n=Max("number"))["n"] or 0
        diff = [{"role": role.code, "permission": CODE, "before": None, "after": "all"}]
        versions.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    # L'ajust es queda: un valor canviat té historial.
    versions = apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE)
    if versions.exists():
        apps.get_model("core", "RolePermission").objects.filter(permission_code=CODE).delete()
        versions.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0152_club_postal_address")]

    operations = [migrations.RunPython(load, unload)]
