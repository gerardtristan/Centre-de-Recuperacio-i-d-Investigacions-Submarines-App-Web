"""ENC-018 (T-M00-08d; 097, P-380): les àrees de textos dels correus d'activitats, llicències,
material i web pública (catàleg: AJ00-T2 a T5), només de l'Administrador, que «edita totes les
àrees»; la de socis no canvia. Una versió nova de la matriu (060). Els ajustos de cada correu els
crea el seu mòdul."""

from django.db import migrations
from django.db.models import Max

CODES = [
    "settings.section.texts-activities",
    "settings.section.texts-licences",
    "settings.section.texts-equipment",
    "settings.section.texts-website",
]
NOTE = "Textos dels correus: una àrea per mòdul, de l'administrador (ENC-018)."


def load(apps, schema_editor):
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    admin = apps.get_model("core", "Role").objects.get(code="administrator")
    diff = []
    for code in CODES:
        _cell, created = RolePermission.objects.get_or_create(
            role=admin, permission_code=code, defaults={"scope": "all"}
        )
        if created:
            diff.append({"role": admin.code, "permission": code, "before": None, "after": "all"})
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    """Només les cel·les que va crear `load` (les del `diff` de la seva versió de la matriu)."""
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        for cell in version.diff:
            RolePermission.objects.filter(
                permission_code=cell["permission"], role__code=cell["role"]
            ).delete()
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0116_manual_payment_correction_permissions")]

    operations = [migrations.RunPython(load, unload)]
