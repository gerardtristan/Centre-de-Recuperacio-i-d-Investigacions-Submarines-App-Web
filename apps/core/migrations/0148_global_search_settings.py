"""ENC-153 (decisió 134; VC-89 i VC-90): els ajustos de la cerca global, `core.search_per_minute`
(30, de 5 a 300) i `core.search_results_per_group` (5, de 3 a 20), i els seus permisos AJ00-4 i
AJ00-5, de l'Administrador. Una versió nova de la matriu (060); patró de la 0132."""

from django.db import migrations
from django.db.models import Max

SETTINGS = {  # clau: (inicial, mínim, màxim)
    "core.search_per_minute": (30, 5, 300),
    "core.search_results_per_group": (5, 3, 20),
}
CODES = [f"settings.edit.{key}" for key in SETTINGS]
NOTE = "Ajustos de la base comuna: límits de la cerca global (ENC-153; AJ00-4 i AJ00-5)."


def load(apps, schema_editor):
    for key, (initial, low, high) in SETTINGS.items():
        apps.get_model("core", "Setting").objects.get_or_create(
            key=key,
            defaults={
                "module": "core",
                "value_type": "integer",
                "initial_value": initial,
                "min_value": low,
                "max_value": high,
            },
        )
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    role = apps.get_model("core", "Role").objects.get(code="administrator")
    diff = []
    for code in CODES:
        _cell, created = apps.get_model("core", "RolePermission").objects.get_or_create(
            role=role, permission_code=code, defaults={"scope": "all"}
        )
        if created:
            diff.append({"role": role.code, "permission": code, "before": None, "after": "all"})
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    # L'ajust només si no té cap versió: l'historial d'un valor canviat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(
        key__in=SETTINGS, versions__isnull=True
    ).delete()
    versions = apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE)
    if versions.exists():
        apps.get_model("core", "RolePermission").objects.filter(
            role__code="administrator", permission_code__in=CODES
        ).delete()
        versions.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0147_needs_edit_until_days")]

    operations = [migrations.RunPython(load, unload)]
