"""ENC-149 (decisions 134 i 138): el permís «Canviar el cost de material previst d'una activitat,
amb nota» (AC23, `activities.material_cost.edit`) surt de la matriu: el cost surt sol i ja no hi ha
res per canviar. Treu les cel·les que hi hagi, també les que l'administrador hagi canviat, amb una
versió nova de la matriu (060). El registre d'activitat antic no es toca."""

from django.db import migrations
from django.db.models import Max

CODE = "activities.material_cost.edit"
NOTE = (
    "Es treu «Canviar el cost de material previst d'una activitat, amb nota» (AC23): el cost surt "
    "sol; decisions 134 i 138 del propietari."
)


def load(apps, schema_editor):
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    cells = RolePermission.objects.filter(permission_code=CODE)
    diff = [
        {"role": role, "permission": CODE, "before": scope, "after": None}
        for role, scope in cells.order_by("role__code").values_list("role__code", "scope")
    ]
    if not diff:
        return
    cells.delete()
    last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
    PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    """Torna les cel·les tal com eren (les del `diff` de la seva versió de la matriu)."""
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        for cell in version.diff:
            RolePermission.objects.get_or_create(
                role=Role.objects.get(code=cell["role"]),
                permission_code=cell["permission"],
                defaults={"scope": cell["before"]},
            )
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0145_activity_journey_texts")]

    operations = [migrations.RunPython(load, unload)]
