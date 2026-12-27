"""ENC-128 (decisió 134, resposta 1; RN-M08-02): el dashboard mostra les xifres exactes i els
ajustos del llindar de grups petits i de l'arrodoniment es retiren (`dashboard/0008`). Aquí
surten de la matriu les cel·les dels seus dos permisos (AJ08-2 i AJ08-6, de la 0078 i la 0095),
que ja no són al catàleg. Una versió nova de la matriu (060) guarda quines eren i amb quin abast,
i desfer la migració les torna a crear igual."""

from django.db import migrations
from django.db.models import Max

CODES = (
    "settings.edit.dashboard.min_group_size",  # AJ08-2
    "settings.edit.dashboard.total_rounding_step",  # AJ08-6
)
NOTE = (
    "Dashboard: xifres exactes per a qui el pot veure (decisió 134). Es retiren els permisos "
    "dels ajustos de la mida mínima d'un grup i de l'arrodoniment dels totals, que ja no existeixen."
)


def load(apps, schema_editor):
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    cells = RolePermission.objects.filter(permission_code__in=CODES)
    diff = [
        {"role": cell.role.code, "permission": cell.permission_code, "before": cell.scope,
         "after": None}
        for cell in cells.select_related("role").order_by("permission_code", "role__code")
    ]  # fmt: skip
    cells.delete()
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    """Només les cel·les que va treure `load` (les del `diff` de la seva versió de la matriu)."""
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        for change in version.diff:
            RolePermission.objects.get_or_create(
                role=Role.objects.get(code=change["role"]),
                permission_code=change["permission"],
                defaults={"scope": change["before"]},
            )
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0130_administrator_all_editable_permissions")]

    operations = [migrations.RunPython(load, unload)]
