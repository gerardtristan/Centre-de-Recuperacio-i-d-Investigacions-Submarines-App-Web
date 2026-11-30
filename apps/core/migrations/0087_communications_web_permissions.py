"""T-M07-38 (decisió 108, A: P-43 B, provisional fins que la junta la confirmi): el Responsable de
comunicació manté la web. Té a la matriu inicial el mateix que l'actual WP1 (Administrador i
President): pàgines, notícies, fotos, ajuda, butlletí, menús i capçalera, i els ajustos de
contingut de la web (veure l'apartat i editar la portada, les dades de contacte i les
alternatives de la baixa). Ni la safata de contacte ni el llistat de subscriptors, ni cap
interruptor; però WP3 (`website.media`, la biblioteca de fotos) sí que toca dades personals: les
fotos poden portar persones, amb el seu consentiment (revisió del lot 3). Una versió nova de la matriu (060). Còpia fixa: una migració no importa el catàleg."""

from django.db import migrations
from django.db.models import Max

ROLE = "communications_manager"
CELLS = {
    "website.pages": "all",
    "website.news": "all",
    "website.media": "all",
    "website.help": "all",
    "website.newsletter": "all",
    "website.chrome": "all",
    "settings.section.website": "read",
    "settings.edit.website.home_activities_count": "all",
    "settings.edit.website.news_on_home": "all",
    "settings.edit.website.club_contact": "all",
    "settings.edit.website.newsletter_alternatives": "all",
}
NOTE = "Web pública: el Responsable de comunicació manté la web (P-43 B, T-M07-38)."


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    role = Role.objects.get(code=ROLE)
    diff = []
    for code, scope in CELLS.items():
        _cell, created = RolePermission.objects.get_or_create(
            role=role, permission_code=code, defaults={"scope": scope}
        )
        if created:
            diff.append({"role": ROLE, "permission": code, "before": None, "after": scope})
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
    dependencies = [("core", "0086_join_email_texts")]

    operations = [migrations.RunPython(load, unload)]
