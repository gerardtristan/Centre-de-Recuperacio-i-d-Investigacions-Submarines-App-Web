"""ENC-146 (decisió 134): tipus de fitxer privat per als fitxers dels comentaris d'una activitat,
xifrat a l'aplicació com la resta (cap clau nova) i sense URL pública."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0141_destroyed_undo_exclusion_reasons")]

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
                    ("activity_file", "Fitxer d'un comentari d'una activitat"),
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
                            "activity_file",
                        ],
                    )
                ),
                name="private_file_kind_valid",
            ),
        ),
    ]
