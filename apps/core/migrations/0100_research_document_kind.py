"""P-545 (decisió 115; RN-M02-60): tipus de fitxer privat per als documents de recerca del
departament, xifrat a l'aplicació com la resta (cap clau nova) i sense URL pública."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0099_administrator_default_settings_115"),
    ]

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
                        ],
                    )
                ),
                name="private_file_kind_valid",
            ),
        ),
    ]
