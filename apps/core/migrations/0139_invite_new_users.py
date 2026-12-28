"""ENC-140 (decisió 134; VC-82 i AJ01-22): l'ajust `accounts.invite_new_users` (encès), amb el seu
permís, de l'Administrador, i el text buit (el per defecte del codi) del correu
`invitacio-no-soci`, a l'àrea de socis. Una versió nova de la matriu (060); patró de la 0135."""

from django.db import migrations
from django.db.models import Max

KEY = "accounts.invite_new_users"
TEXT_KEY = "texts-members.invitacio-no-soci"
CODE = f"settings.edit.{KEY}"
NOTE = "Ajustos de socis: invitació automàtica del compte als no socis (ENC-140; AJ01-22)."


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    Setting.objects.get_or_create(
        key=KEY, defaults={"module": "members", "value_type": "boolean", "initial_value": True}
    )
    Setting.objects.get_or_create(
        key=TEXT_KEY,
        defaults={
            "module": "texts-members",
            "value_type": "text",
            "initial_value": "",
            "max_length": 5000,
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
    # Els ajustos només si no tenen cap versió: l'historial d'un valor canviat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(
        key__in=[KEY, TEXT_KEY], versions__isnull=True
    ).delete()
    versions = apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE)
    if versions.exists():
        apps.get_model("core", "RolePermission").objects.filter(
            role__code="administrator", permission_code=CODE
        ).delete()
        versions.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0137_non_members_file_permissions")]

    operations = [migrations.RunPython(load, unload)]
