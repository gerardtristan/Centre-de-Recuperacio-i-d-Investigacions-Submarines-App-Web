"""Onada 7 (decisions 134 i 141; VC-93 a VC-97): els ajustos nous de l'ENC-166 (els trams dels
pendents per antiguitat), l'ENC-171 (instructors) i l'ENC-173 (quant triga cada tràmit), i els seus
permisos AJ5b-19, AJ02-34 a AJ02-36 i AJ08-7. Una versió nova de la matriu (060); patró de la 0148."""

from django.db import migrations
from django.db.models import Max

ADMIN = "administrator"
SETTINGS = {  # clau: (apartat, tipus, inicial, mínim, màxim, valors com a màxim, qui l'edita)
    "dashboard.duration_min_cases": ("dashboard", "integer", 5, 3, 50, None, (ADMIN,)),
    "treasury.aging_buckets": (
        "payments", "integer_list", [30, 60], 1, 365, 5, (ADMIN, "treasurer"),
    ),
    "activities.instructor_rest_hours": (
        "activities", "integer", 0, 0, 48, None, (ADMIN, "courses_manager"),
    ),
    "activities.instructor_max_sessions_week": (
        "activities", "integer", 0, 0, 50, None, (ADMIN, "courses_manager"),
    ),
    "activities.availability_keep_days": (
        "activities", "integer", 90, 7, 365, None, (ADMIN, "courses_manager"),
    ),
}  # fmt: skip
CODES = [f"settings.edit.{key}" for key in SETTINGS]
NOTE = "Ajustos de l'onada 7: antiguitat dels pendents, instructors i durada dels tràmits."


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for key, (module, kind, initial, low, high, length, editors) in SETTINGS.items():
        apps.get_model("core", "Setting").objects.get_or_create(
            key=key,
            defaults={
                "module": module,
                "value_type": kind,
                "initial_value": initial,
                "min_value": low,
                "max_value": high,
                "max_length": length,
            },
        )
        code = f"settings.edit.{key}"
        for role in Role.objects.filter(code__in=editors).order_by("code"):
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
        apps.get_model("core", "RolePermission").objects.filter(permission_code__in=CODES).delete()
        versions.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0150_search_synonyms")]

    operations = [migrations.RunPython(load, unload)]
