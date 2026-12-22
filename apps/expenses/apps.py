from django.apps import AppConfig


class ExpensesConfig(AppConfig):
    name = "apps.expenses"
    verbose_name = "Despeses"

    def ready(self):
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
