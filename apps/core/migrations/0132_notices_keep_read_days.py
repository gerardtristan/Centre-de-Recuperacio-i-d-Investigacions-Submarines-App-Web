"""ENC-127 (decisió 134; VC-78): l'ajust `core.notices_keep_read_days`, els dies que es guarden els
avisos llegits a la safata (0 d'inici: no se n'esborra cap sol; fins a 365), i el seu permís AJ00-3,
de l'Administrador. Una versió nova de la matriu (060), amb el patró de la 0120."""

from django.db import migrations
from django.db.models import Max

KEY = "core.notices_keep_read_days"
CODE = f"settings.edit.{KEY}"
NOTE = "Ajustos de la base comuna: dies que es guarden els avisos llegits (ENC-127; AJ00-3)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "core",
            "value_type": "integer",
            "initial_value": 0,
            "min_value": 0,
            "max_value": 365,
        },
    )
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    _cell, created = apps.get_model("core", "RolePermission").objects.get_or_create(
        role=apps.get_model("core", "Role").objects.get(code="administrator"),
        permission_code=CODE,
        defaults={"scope": "all"},
    )
    if created:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        diff = [{"role": "administrator", "permission": CODE, "before": None, "after": "all"}]
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    # L'ajust només si no té cap versió: l'historial d'un valor canviat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key=KEY, versions__isnull=True).delete()
    versions = apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE)
    if versions.exists():
        apps.get_model("core", "RolePermission").objects.filter(
            role__code="administrator", permission_code=CODE
        ).delete()
        versions.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0131_retire_dashboard_small_group_permissions")]

    operations = [migrations.RunPython(load, unload)]
