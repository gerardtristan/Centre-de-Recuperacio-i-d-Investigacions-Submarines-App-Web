"""ENC-134 (decisió 134; RN-M06-29): el tipus de fitxer privat dels documents d'una llicència,
xifrat a l'aplicació, i els permisos LC12 (secretaria i administrador), AJ06-6, AJ06-7 i AJ02-32
(administrador), en una versió nova de la matriu (060), amb el patró de la 0127."""

from django.db import migrations, models
from django.db.models import Max

CELLS = (
    ("secretary", "licences.documents"),  # LC12
    ("administrator", "licences.documents"),
    ("administrator", "settings.edit.licences.document_retention_months"),  # AJ06-6
    ("administrator", "settings.edit.licences.identity_copy_days"),  # AJ06-7
    ("administrator", "settings.edit.activities.filing_identity_copy"),  # AJ02-32
)
NOTE = "Documents de les llicències i conservació (ENC-134; LC12, AJ06-6, AJ06-7 i AJ02-32)."


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for role, code in CELLS:
        _cell, created = RolePermission.objects.get_or_create(
            role=Role.objects.get(code=role), permission_code=code, defaults={"scope": "all"}
        )
        if created:
            diff.append({"role": role, "permission": code, "before": None, "after": "all"})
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
    dependencies = [("core", "0137_non_members_file_permissions")]

    operations = [
        migrations.RemoveConstraint(
            model_name="privatefile",
            name="private_file_kind_valid",
        ),
        migrations.AlterField(
            model_name="privatefile",
            name="kind",
            field=models.CharField(
                choices=[
                    ("gdpr_export", "Exportació de dades (RGPD)"),
                    ("payment_proof", "Comprovant d'un pagament a mà"),
                    ("expense_invoice", "Factura d'una despesa"),
                    ("expense_bank_proof", "Comprovant del banc d'una despesa"),
                    ("expense_masked_copy", "Còpia amb l'IBAN emmascarat"),
                    ("issued_invoice", "PDF d'una factura emesa"),
                    ("grant_package", "Paquet de justificació d'un ajut"),
                    ("certification_photo", "Foto del carnet d'una titulació"),
                    ("environment_photo", "Foto d'una sortida de medi ambient"),
                    ("research_document", "Document de recerca"),
                    ("grant_resolution", "Resolució d'un ajut"),
                    ("licence_document", "Document d'una llicència"),
                ],
                max_length=20,
                verbose_name="tipus",
            ),
        ),
        migrations.AddConstraint(
            model_name="privatefile",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    (
                        "kind__in",
                        [
                            "gdpr_export",
                            "payment_proof",
                            "expense_invoice",
                            "expense_bank_proof",
                            "expense_masked_copy",
                            "issued_invoice",
                            "grant_package",
                            "certification_photo",
                            "environment_photo",
                            "research_document",
                            "grant_resolution",
                            "licence_document",
                        ],
                    )
                ),
                name="private_file_kind_valid",
            ),
        ),
        migrations.RunPython(load, unload),
    ]
