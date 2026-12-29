from django.apps import AppConfig


class GrantsConfig(AppConfig):
    name = "apps.grants"
    verbose_name = "Ajuts"

    def ready(self):
        # La Junta a AJ4, AJ5 i AJ13: només les sol·licituds de què és responsable (059).
        from apps.core.permissions import register_scope_check

        register_scope_check(
            "own_applications",
            lambda account, obj: getattr(obj, "responsible_id", None) == account.person_id,
        )

        # RN-RP-12 (T-RP-02b): sol·licituds a «Sense responsable».
        from apps.core import orphans

        from . import services

        orphans.register(services.orphan_rows)

        # T-M09A-10b (RN-M09A-18): avisos si canvia una despesa d'una versió enviada.
        from apps.expenses import documents
        from apps.expenses import services as expenses

        from . import package

        expenses.expense_annulled.connect(package.on_expense_annulled)
        documents.document_marked_illegible.connect(package.on_document_marked_illegible)

        # RN-M09A-10 (MAN-82): l'import d'una despesa no baixa del que té imputat als ajuts.
        from . import justification

        expenses.register_amount_check(justification.check_amount)

        # C5 (ENC-032): la junta obre els documents de les despeses lligades a un ajut que veu.
        from apps.core import files
        from apps.core.models import PrivateFile

        for kind in documents.FILE_KINDS:
            files.register_access_check(kind, justification.sees_document)

        # RN-M09A-11 (MAN-77): un paquet sense enviar que ja no és vàlid no l'obre ningú.
        files.register_access_guard(PrivateFile.Kind.GRANT_PACKAGE, package.can_download)

        # RN-M09-31: el proveïdor d'un ajut obert no perd el nom ni el NIF, i després el termini
        # compta des que l'ajut es tanca o es denega.
        from apps.expenses import retention

        retention.register_hold(justification.supplier_term)
        retention.register_income_hold(justification.income_term)

        # ENC-021: l'exportació i l'esborrat RGPD dels ajuts (P-1044 A, decisió 128).
        from apps.core import privacy as core_privacy

        from . import privacy

        core_privacy.register(
            "ajuts",
            core_privacy.Module(
                export=privacy.export_personal_data,
                anonymise=privacy.anonymise,
                audit_targets=privacy.audit_targets,
                describe=privacy.describe,
                blockers=privacy.blockers,
            ),
        )

        # ENC-018 (e): els textos dels correus que s'editen des d'«Ajustos» (T-M00-08).
        from apps.core import texts

        from . import email_texts

        texts.register_emails(email_texts.EMAILS)
