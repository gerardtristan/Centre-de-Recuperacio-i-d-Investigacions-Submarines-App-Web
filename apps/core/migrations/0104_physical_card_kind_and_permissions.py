"""Decisió 119 (T-DX-227b): el tipus de càrrec «carnet» (el carnet físic, un pagament puntual) i
els permisos dels quatre ajustos `members.cards.*` (catàleg: AJ01-13 a AJ01-16). Una versió nova
de la matriu (060), amb el patró de la 0096. Els ajustos els crea `members/0029`."""

from django.db import migrations, models
from django.db.models import Max

CELLS = {
    "settings.edit.members.cards.physical_and_number_enabled": {"administrator": "all"},
    "settings.edit.members.cards.physical_price_cents": {
        "treasurer": "all",
        "administrator": "all",
    },
    "settings.edit.members.cards.physical_delivery_days": {
        "secretary": "all",
        "administrator": "all",
    },
    "settings.edit.members.cards.physical_department": {"treasurer": "all", "administrator": "all"},
}
NOTE = "Socis: número de carnet i carnet físic (decisió 119, provisional; P-984)."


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
    # shortcut: depèn de la 0098 només per provar-la; abans de pujar-la, de la 0103 del PILOT.
    dependencies = [
        ("core", "0098_retention_settings_115"),
        ("treasury", "0019_moviments_casats"),
    ]

    operations = [
        migrations.RemoveConstraint(model_name="charge", name="charge_kind_valid"),
        migrations.AlterField(
            model_name="charge",
            name="kind",
            field=models.CharField(
                choices=[
                    ("fee", "Quota"),
                    ("enrolment", "Inscripció"),
                    ("licence", "Llicència"),
                    ("card", "Carnet físic"),
                ],
                max_length=10,
                verbose_name="tipus",
            ),
        ),
        migrations.AddConstraint(
            model_name="charge",
            constraint=models.CheckConstraint(
                condition=models.Q(("kind__in", ["fee", "enrolment", "licence", "card"])),
                name="charge_kind_valid",
            ),
        ),
        migrations.RunPython(load, unload),
    ]
