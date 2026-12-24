from django.apps import AppConfig


class InvoicingConfig(AppConfig):
    name = "apps.invoicing"
    verbose_name = "Facturació"

    def ready(self):
        from apps.core import business_settings, events

        from . import services

        # 049: la factura d'un cobrament neix de l'esdeveniment, no de qui cobra.
        events.subscribe(events.CHARGE_PAID, services.on_charge_paid)
        business_settings.register_check(
            services.ENABLED_KINDS,
            services.check_enabled_kinds,
            normalise=business_settings.canonical_list,
        )

        # ENC-021: l'exportació i l'esborrat RGPD de les factures (L-M09-07): es bloquegen.
        from apps.core import privacy as core_privacy

        from . import privacy

        core_privacy.register(
            "factures",
            core_privacy.Module(
                export=privacy.export_personal_data,
                anonymise=privacy.anonymise,
                audit_targets=privacy.audit_targets,
                economic_reasons=privacy.economic_reasons,
                describe=privacy.describe,
                blockers=privacy.blockers,
            ),
        )
        # El PDF d'una persona esborrada no s'obre sense M13 i motiu (P-1045 B, decisió 128).
        from apps.core import files, locked_data
        from apps.core.models import PrivateFile

        files.register_access_guard(PrivateFile.Kind.ISSUED_INVOICE, privacy.pdf_can_open)
        locked_data.register_record_date(privacy.last_issued_on)  # ENC-041: el termini legal

        # ENC-018 (e): els textos dels correus que s'editen des d'«Ajustos» (T-M00-08).
        from apps.core import texts

        from . import email_texts

        texts.register_emails(email_texts.EMAILS)
