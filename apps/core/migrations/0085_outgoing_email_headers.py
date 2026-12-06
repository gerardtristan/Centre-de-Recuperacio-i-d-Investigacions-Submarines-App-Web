"""T-M07-33 (108, C.5; P-622 B): les capçaleres de la baixa d'un clic a cada correu del butlletí
(`OutgoingEmail.headers`), i el permís per editar les alternatives de la pàgina de baixa
(`website.newsletter_alternatives`, P-428) a qui fa el butlletí (WP6: l'administrador i el
President). Una versió nova de la matriu (060). La còpia fixa de les cel·les és la del catàleg
d'aquest moment: una migració no importa el catàleg."""

from django.db import migrations, models
from django.db.models import Max

CELLS = {
    "settings.edit.website.newsletter_alternatives": {"administrator": "all", "president": "all"}
}
NOTE = "Web pública: alternatives de la pàgina de baixa del butlletí (T-M07-33; P-428)."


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
    dependencies = [("core", "0084_website_chrome_permission")]

    operations = [
        migrations.AddField(
            model_name="outgoingemail",
            name="headers",
            field=models.JSONField(blank=True, default=dict, verbose_name="capçaleres"),
        ),
        migrations.RunPython(load, unload),
    ]
