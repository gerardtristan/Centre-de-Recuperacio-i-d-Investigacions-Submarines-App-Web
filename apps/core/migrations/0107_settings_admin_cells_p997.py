"""P-997 A (resposta del propietari del 16/12/2026): l'administrador, «Sí» als 12 ajustos que la
P-992 va posar al catàleg sense cap cel·la (AJ02-26, AJ02-27 i AJ07-15 a AJ07-24); els altres
rols, com abans. Una versió nova de la matriu (060), amb el patró de la 0104."""

from django.db import migrations
from django.db.models import Max

CODES = [
    "settings.edit.activities.environment_photos_enabled",
    "settings.edit.activities.cancellation_text",
    "settings.edit.website.youtube_enabled",
    "settings.edit.website.youtube_notice",
    "settings.edit.website.video_upload_enabled",
    "settings.edit.website.autosave_seconds",
    "settings.edit.website.upload_max_mb",
    "settings.edit.website.pdf_uploads_enabled",
    "settings.edit.website.news_page_size",
    "settings.edit.website.unknown_author",
    "settings.edit.website.join_emails_enabled",
    "settings.edit.website.client_exception_enabled",
]
NOTE = "Ajustos de les activitats i de la web: l'administrador edita els 12 sense cel·la (P-997 A)."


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
    # Provisional: la dependència final és ("core", "0106_third_party_notice_text").
    dependencies = [("core", "0104_physical_card_kind_and_permissions")]

    operations = [migrations.RunPython(load, unload)]
