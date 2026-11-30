"""T-M07-35 (108, C.4): els ajustos buits (el text per defecte del codi) dels dos correus
editables per fer-se soci, a l'àrea de socis (`texts-members`, T-M00-08d; patró de la 0049): la
benvinguda a qui crea un compte i no és soci i el seguiment als subscrits al butlletí. I la cel·la
de l'administrador per canviar els dies del seguiment (`website.join_followup_days`), amb una
versió nova de la matriu (060). Una migració no importa el catàleg: còpia fixa."""

from django.db import migrations
from django.db.models import Max

KEYS = ["texts-members.benvinguda-compte", "texts-members.seguiment-fer-se-soci"]
CELLS = {"settings.edit.website.join_followup_days": {"administrator": "all"}}
NOTE = "Web pública: dies del seguiment per fer-se soci (T-M07-35)."


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for key in KEYS:
        Setting.objects.get_or_create(
            key=key,
            defaults={
                "module": "texts-members",
                "value_type": "text",
                "initial_value": "",
                "max_length": 5000,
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
    # Els textos només si no tenen cap versió: l'historial d'un text editat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(key__in=KEYS, versions__isnull=True).delete()
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        for cell in version.diff:
            RolePermission.objects.filter(
                permission_code=cell["permission"], role__code=cell["role"]
            ).delete()
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0085_outgoing_email_headers")]

    operations = [migrations.RunPython(load, unload)]
