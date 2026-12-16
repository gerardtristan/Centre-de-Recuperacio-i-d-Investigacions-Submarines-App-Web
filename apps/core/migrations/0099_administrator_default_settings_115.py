"""Regla general «qui pot…» (decisió 115): l'Administrador té per defecte els permisos que el pla
dona al Tresorer per editar els països de l'IBAN del mandat (AJ5b-10, VC-54, P-386) i el llindar
de marge baix i els dies dels avisos dels ajuts (VC-31, VC-36 i VC-37, P-504). Només s'afegeix la
cel·la de l'Administrador; el Tresorer es queda. Si la cel·la ja hi és (algú l'ha canviada a
l'editor), no es toca. Una versió nova de la matriu (060)."""

from django.db import migrations
from django.db.models import Max

CODES = (
    "settings.edit.payments.mandate_countries",
    "settings.edit.margin.low_margin_threshold_cents",
    "settings.edit.grants.deadline_reminder_days",
    "settings.edit.grants.requirement_reminder_days",
)
NOTE = (
    "Regla general «qui pot…» (115): l'administrador edita els països de l'IBAN (P-386), el "
    "llindar de marge baix i els dies dels avisos dels ajuts (P-504)."
)


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    admin = Role.objects.get(code="administrator")
    diff = []
    for code in CODES:
        _cell, created = RolePermission.objects.get_or_create(
            role=admin, permission_code=code, defaults={"scope": "all"}
        )
        if created:
            diff.append(
                {"role": "administrator", "permission": code, "before": None, "after": "all"}
            )
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    RolePermission = apps.get_model("core", "RolePermission")
    Version = apps.get_model("core", "PermissionMatrixVersion")
    # Només les cel·les que va crear aquesta migració (les de la seva versió de la matriu).
    for version in Version.objects.filter(note=NOTE):
        for change in version.diff:
            RolePermission.objects.filter(
                role__code=change["role"], permission_code=change["permission"]
            ).delete()
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0098_retention_settings_115")]

    operations = [migrations.RunPython(load, unload)]
