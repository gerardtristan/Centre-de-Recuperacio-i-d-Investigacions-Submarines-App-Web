from django.apps import AppConfig


class ExpensesConfig(AppConfig):
    name = "apps.expenses"
    verbose_name = "Despeses"

    def ready(self):
        # C5 (ENC-032): amb el permís, els documents de les despeses que es poden veure.
        from apps.core import files

        from . import documents

        for kind in documents.FILE_KINDS:
            files.register_access_check(kind, documents.sees_expenses)

        # ENC-021: l'exportació i l'esborrat RGPD de les despeses.
        from apps.core import privacy as core_privacy

        from . import privacy

        core_privacy.register(
            "despeses",
            core_privacy.Module(
                export=privacy.export_personal_data,
                anonymise=privacy.anonymise,
                audit_targets=privacy.audit_targets,
                notes=privacy.admin_notes,
            ),
        )

        # ENC-018 (e): els textos dels correus que s'editen des d'«Ajustos» (T-M00-08).
        from apps.core import texts

        from . import email_texts

        texts.register_emails(email_texts.EMAILS)
