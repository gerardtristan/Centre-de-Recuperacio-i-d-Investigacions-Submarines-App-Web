"""ENC-146 (decisió 134; VC-87 i AJ02-33): l'ajust `activities.comment_file_types`, els formats que
es poden adjuntar als comentaris d'una activitat, amb el tipus d'ajust «una o més opcions» i el seu
permís, de l'Administrador. Una versió nova de la matriu (060); patró de la 0140."""

from django.db import migrations, models
from django.db.models import Max

KEY = "activities.comment_file_types"
CODE = f"settings.edit.{KEY}"
NOTE = "Ajustos d'activitats: formats dels fitxers dels comentaris (ENC-146; AJ02-33)."
# L'extensió sense punt, que `files.types_of` passa a tipus, i el nom que es llegeix. Sense HEIC
# (P-1304 A).
FORMATS = [
    ["jpg", "Imatge JPG (.jpg)"],
    ["png", "Imatge PNG (.png)"],
    ["webp", "Imatge WebP (.webp)"],
    ["pdf", "PDF (.pdf)"],
    ["docx", "Word (.docx)"],
    ["pptx", "PowerPoint (.pptx)"],
    ["xlsx", "Excel (.xlsx)"],
    ["odt", "Text de LibreOffice (.odt)"],
    ["odp", "Presentació de LibreOffice (.odp)"],
    ["ods", "Full de càlcul de LibreOffice (.ods)"],
    ["txt", "Text sense format (.txt)"],
    ["csv", "Taula de dades (.csv)"],
]


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY,
        defaults={
            "module": "activities",
            "value_type": "choice_list",
            "initial_value": [code for code, _label in FORMATS],
            "choices": FORMATS,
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
    dependencies = [("core", "0143_activity_file_kind")]

    operations = [
        migrations.AlterField(
            model_name="setting",
            name="value_type",
            field=models.CharField(
                choices=[
                    ("integer", "Enter"),
                    ("cents", "Import en cèntims"),
                    ("boolean", "Sí o no"),
                    ("text", "Text"),
                    ("choice", "Opció"),
                    ("url", "URL"),
                    ("day_month", "Dia i mes"),
                    ("integer_list", "Llista d'enters"),
                    ("choice_list", "Una o més opcions"),
                ],
                max_length=20,
                verbose_name="tipus",
            ),
        ),
        migrations.RunPython(load, unload),
    ]
