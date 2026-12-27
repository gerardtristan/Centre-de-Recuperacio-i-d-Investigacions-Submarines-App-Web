"""ENC-123 (decisió 134; VC-80): l'ajust `members.detail_rows`, les files de cada secció de la fitxa
del soci en obrir-la i les que afegeix «Carrega'n més» (5; d'1 a 50), i el seu permís AJ01-21, de
l'Administrador. Una versió nova de la matriu (060), amb el patró de la 0132."""

from django.db import migrations
from django.db.models import Max

KEY = "members.detail_rows"
CODE = f"settings.edit.{KEY}"
NOTE = "Ajustos de socis: files de cada secció de la fitxa (ENC-123; AJ01-21)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "members",
            "value_type": "integer",
            "initial_value": 5,
            "min_value": 1,
            "max_value": 50,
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
    dependencies = [("core", "0134_unaccent")]

    operations = [migrations.RunPython(load, unload)]
