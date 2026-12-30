"""ENC-153 (decisió 134; VC-91): els sinònims de la cerca global, `core.search_synonyms`, una línia per
paraula («cobrar = Pagaments»), i el seu permís AJ00-6, de l'Administrador. Una versió nova de la
matriu (060); patró de la 0148."""

from django.db import migrations
from django.db.models import Max

KEY = "core.search_synonyms"
CODE = f"settings.edit.{KEY}"
INITIAL = "\n".join(
    (
        "cobrar = Pagaments",
        "domiciliació = Mètodes i mandats",
        "morós = Quotes i impagats",
        "neoprè = Inventari",
        "ampolla = Inventari",
    )
)
NOTE = "Ajustos de la base comuna: els sinònims de la cerca global (ENC-153; AJ00-6)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "core",
            "value_type": "text",
            "initial_value": INITIAL,
            "max_length": 2000,
        },
    )
    role = apps.get_model("core", "Role").objects.get(code="administrator")
    _cell, created = apps.get_model("core", "RolePermission").objects.get_or_create(
        role=role, permission_code=CODE, defaults={"scope": "all"}
    )
    if created:
        PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
        diff = [{"role": role.code, "permission": CODE, "before": None, "after": "all"}]
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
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
    dependencies = [("core", "0149_trigram")]

    operations = [migrations.RunPython(load, unload)]
