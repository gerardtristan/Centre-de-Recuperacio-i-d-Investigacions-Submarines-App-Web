"""P-245 B (decisió 131; VC-75): l'ajust `core.event_alert_days`, cada quants dies com a màxim es
torna a avisar l'administrador d'una mateixa tasca interna que falla (1 d'inici, d'1 a 30), i el
seu permís AJ00-2, de l'Administrador. Una versió nova de la matriu (060), amb el patró de la
0098."""

from django.db import migrations
from django.db.models import Max

KEY = "core.event_alert_days"
CODE = f"settings.edit.{KEY}"
NOTE = "Ajustos de la base comuna: avís d'una tasca interna que falla (P-245; AJ00-2)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "core",
            "value_type": "integer",
            "initial_value": 1,
            "min_value": 1,
            "max_value": 30,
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
    dependencies = [("core", "0119_audit_third_party_reference")]

    operations = [migrations.RunPython(load, unload)]
