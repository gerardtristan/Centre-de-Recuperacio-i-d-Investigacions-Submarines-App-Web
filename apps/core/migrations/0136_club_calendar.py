"""ENC-170 (decisió 134; VC-81): el calendari del club (`ClubDay`, que neix buit) i el permís del
seu apartat d'ajustos, `settings.section.calendar` (AJ00-C): «Sí» per a la Secretaria i
l'Administrador. Una versió nova de la matriu (060), amb el patró de la 0127."""

from django.db import migrations, models
from django.db.models import Max

CODE = "settings.section.calendar"
ROLES = ("secretary", "administrator")
NOTE = "Ajustos: el calendari del club, els festius i els dies tancats (ENC-170; AJ00-C)."


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for role in ROLES:
        _cell, created = RolePermission.objects.get_or_create(
            role=Role.objects.get(code=role), permission_code=CODE, defaults={"scope": "all"}
        )
        if created:
            diff.append({"role": role, "permission": CODE, "before": None, "after": "all"})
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
    dependencies = [("core", "0135_member_detail_rows")]

    operations = [
        migrations.CreateModel(
            name="ClubDay",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("date", models.DateField(unique=True, verbose_name="data")),
                ("name", models.CharField(max_length=80, verbose_name="nom")),
                (
                    "kind",
                    models.CharField(
                        choices=[("holiday", "Festiu"), ("closed", "El club tanca")],
                        max_length=10,
                        verbose_name="tipus",
                    ),
                ),
                (
                    "yearly",
                    models.BooleanField(default=False, verbose_name="es repeteix cada any"),
                ),
            ],
            options={
                "verbose_name": "dia del calendari del club",
                "verbose_name_plural": "dies del calendari del club",
                "ordering": ["date"],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(("kind__in", ["holiday", "closed"])),
                        name="clubday_kind_valid",
                    )
                ],
            },
        ),
        migrations.RunPython(load, unload),
    ]
