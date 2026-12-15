"""Decisió 115 (Q-14, P-412, P-486): els terminis de conservació són ajustos.

- `core.locked_data_retention_years`: 6 anys d'inici (Codi de comerç, art. 30), de 6 (el mínim
  legal) a 10 (Llei 10/2010, art. 25; P-920). Substitueix la variable d'entorn
  `LOCKED_DATA_RETENTION_YEARS`, que en treu aquesta tasca.
- Les cel·les de l'Administrador: l'apartat nou d'ajustos de la base comuna (AJ00, «Cons.»), el
  termini (AJ00-1), el bloqueig dels missatges de contacte (AJ07-14; l'ajust és de `website/0036`)
  i la consulta dels missatges bloquejats (WP11).

Una versió nova de la matriu (060). Patró de la 0094. Una migració no importa el catàleg: còpia
fixa."""

from django.db import migrations
from django.db.models import Max

KEY = "core.locked_data_retention_years"
CELLS = {
    "settings.section.core": {"administrator": "read"},
    "settings.edit.core.locked_data_retention_years": {"administrator": "all"},
    "settings.edit.website.contact_blocked_months": {"administrator": "all"},
    "website.contact_blocked.view": {"administrator": "all"},
}
NOTE = "Conservació de dades: terminis com a ajustos (decisió 115; Q-14, P-412, P-486)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "core",
            "value_type": "integer",
            "initial_value": 6,
            "min_value": 6,
            "max_value": 10,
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
    dependencies = [("core", "0097_private_file_folders")]

    operations = [migrations.RunPython(load, unload)]
