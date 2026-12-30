"""ENC-154 (decisió 134; VC-92 i AJ01-23): les dreceres de la pàgina d'inici de l'administració, amb
l'ajust `accounts.max_shortcuts` (24, de 4 a 60) i el permís per editar-lo, de l'Administrador. Una
versió nova de la matriu (060); patró de `core/0148`."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
from django.db.models import Max

KEY = "accounts.max_shortcuts"
CODE = f"settings.edit.{KEY}"
NOTE = "Ajustos de socis: màxim de dreceres de l'inici de l'administració (ENC-154; AJ01-23)."


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "members",
            "value_type": "integer",
            "initial_value": 24,
            "min_value": 4,
            "max_value": 60,
        },
    )
    role = apps.get_model("core", "Role").objects.get(code="administrator")
    _cell, created = apps.get_model("core", "RolePermission").objects.get_or_create(
        role=role, permission_code=CODE, defaults={"scope": "all"}
    )
    if created:
        PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(
            number=last + 1,
            note=NOTE,
            diff=[{"role": role.code, "permission": CODE, "before": None, "after": "all"}],
        )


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
    dependencies = [
        ("accounts", "0016_passkeys"),
        ("core", "0148_global_search_settings"),
    ]

    operations = [
        migrations.CreateModel(
            name="Shortcut",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("name", models.CharField(max_length=40, verbose_name="nom")),
                (
                    "path",
                    models.CharField(max_length=500, verbose_name="camí intern, amb els filtres"),
                ),
                ("icon", models.CharField(max_length=30, verbose_name="icona")),
                ("position", models.PositiveIntegerField(verbose_name="ordre")),
                (
                    "account",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="shortcuts",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "drecera",
                "verbose_name_plural": "dreceres",
                "ordering": ["position", "pk"],
            },
        ),
        migrations.RunPython(load, unload),
    ]
