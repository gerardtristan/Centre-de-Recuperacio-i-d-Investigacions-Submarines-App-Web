from django.apps import AppConfig
from django.db.models.signals import post_migrate, post_save


class PaymentsConfig(AppConfig):
    name = "apps.payments"
    verbose_name = "Pagaments"

    def ready(self):
        from . import checks  # registra les comprovacions d'arrencada

        checks.refuse_fake_integrations()

        # Esborrat RGPD i exportació (L-M05a-06): el nucli crida els mòduls registrats.
        from apps.core import locked_data
        from apps.core import privacy as core_privacy

        from . import privacy

        locked_data.register_records(privacy.records)
        core_privacy.register(
            "pagaments",
            core_privacy.Module(
                export=privacy.export,
                anonymise=privacy.anonymise,
                audit_targets=privacy.audit_targets,
                audit_reasons=privacy.audit_reasons,
                economic_reasons=privacy.economic_reasons,
                describe=privacy.describe,
            ),
        )

        # ENC-018 (c): els textos dels correus, editables a Configuració → Ajustos (P-383 B).
        from apps.core import business_settings, texts

        from . import email_texts, mandates, returns

        texts.register_emails(email_texts.EMAILS)

        # P-291: les llistes de codis de retorn no poden compartir cap codi.
        for key in returns.RETURN_CODE_LISTS:
            business_settings.register_check(
                key,
                returns.check_codes(key),
                normalise=business_settings.canonical_list,
                lock_with=returns.RETURN_CODE_LISTS,
            )
        # P-123: els països de l'IBAN admesos al mandat.
        business_settings.register_check(
            mandates.IBAN_COUNTRIES,
            mandates.check_countries,
            normalise=business_settings.canonical_list,
        )
        # Decisió 121: l'identificador de creditor.
        business_settings.register_check(
            mandates.CREDITOR_IDENTIFIER,
            mandates.check_creditor,
            normalise=mandates.normalise_creditor,
        )

        # P-131: la configuració del proveïdor demana un codi TOTP nou per desar-la.
        from . import providers

        business_settings.register_family(
            providers.SWITCHES,
            providers.switch_label,
            totp=True,
            notice="avis-canvi-metodes-pagament",  # P-131b: l'assumpte que va triar el propietari
        )

        from . import search  # ENC-153

        search.register()

        from .setup import ensure_transit_account

        post_migrate.connect(ensure_transit_account, sender=self)

        from apps.core import charges, guest_links
        from apps.core.models import Payment, PaymentCancellation

        from . import attempts, checkout
        from .transfers import on_cancellation_saved, on_payment_saved

        # P-12: cap pagament a mà amb un intent que potser ja ha cobrat el càrrec.
        charges.register_manual_payment_guard(attempts.clear_manual_payment)
        charges.register_cancel_guard(attempts.ensure_cancel_allowed)  # RN-M05b-22
        guest_links.register_hold(checkout.under_review)  # MAN-80

        # T-M05b-06: una transferència conciliada a la 04 dona l'intent per pagat i el rebut.
        post_save.connect(on_payment_saved, sender=Payment, dispatch_uid="payments.transfer_paid")
        # T-M05b-29: la 045 la torna a pendent; l'intent es cancel·la i el rebut s'anul·la.
        post_save.connect(
            on_cancellation_saved,
            sender=PaymentCancellation,
            dispatch_uid="payments.transfer_reverted",
        )
