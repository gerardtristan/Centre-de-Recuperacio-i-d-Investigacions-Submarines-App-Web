"""T-M07-26 (addenda de la 106, RN-M07-24): el WP1 (`website.pages`) es parteix. `website.pages`
passa a ser WP1a (editar esborranys i triar les destacades); WP1b (`website.publish`: publicar,
programar, retirar i restaurar) i WP10 (`website.patterns`: patrons) tenen la configuració
inicial de l'actual WP1 (Administrador, President i, des de la T-M07-38, Resp. comunicació). I
l'administrador encén el flux de revisió (`website.review_flow_enabled`, AJ07-11). Una versió
nova de la matriu (060). Còpia fixa: una migració no importa el catàleg."""

from django.db import migrations
from django.db.models import Max

WP1 = {"administrator": "all", "president": "all", "communications_manager": "all"}
CELLS = {
    "website.publish": WP1,
    "website.patterns": WP1,
    "settings.edit.website.review_flow_enabled": {"administrator": "all"},
}
NOTE = "Web pública: WP1 partit en WP1a, WP1b i WP10, i el flux de revisió (T-M07-26)."


def load(apps, schema_editor):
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
    """Només les cel·les que va crear `load`."""
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        for cell in version.diff:
            RolePermission.objects.filter(
                permission_code=cell["permission"], role__code=cell["role"]
            ).delete()
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0087_communications_web_permissions")]

    operations = [migrations.RunPython(load, unload)]
