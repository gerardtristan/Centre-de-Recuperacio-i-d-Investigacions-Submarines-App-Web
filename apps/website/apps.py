from django.apps import AppConfig


class WebsiteConfig(AppConfig):
    name = "apps.website"
    verbose_name = "Web pública i ajuda"

    def ready(self):
        from apps.accounts.signals import email_verified
        from apps.core import events
        from apps.core import privacy as core_privacy

        from . import clients, join_emails, newsletter, privacy

        # T-M07-32 (108, C.2): la casella del compte nou subscriu en confirmar el correu.
        email_verified.connect(newsletter.on_email_verified, dispatch_uid="website-newsletter")
        # T-M07-35 (108, C.4): la benvinguda a qui no és soci (apagada d'inici).
        email_verified.connect(join_emails.on_email_verified, dispatch_uid="website-welcome")
        # T-M07-36 (decisió 108, C.3): l'excepció de client escolta els pagaments (apagada, res).
        events.subscribe(events.CHARGE_PAID, clients.on_charge_paid)

        # T-M07-26b (CA-M07-29): l'abast «per pàgina» de WP1a i WP1b, les pàgines assignades.
        from apps.core.permission_catalog import SCOPE_OWN_PAGES
        from apps.core.permissions import register_scope_check

        from . import pages

        register_scope_check(SCOPE_OWN_PAGES, pages.assigned)

        # T-M07-15 (CA-M07-21): l'exportació i l'esborrat RGPD dels missatges i del butlletí.
        core_privacy.register(
            "web",
            core_privacy.Module(
                export=privacy.export,
                anonymise=privacy.anonymise,
                audit_targets=privacy.audit_targets,
                describe=privacy.describe,
                addresses=True,  # el correu de contacte, que la 00 ja ha buidat en cridar-lo
            ),
        )

        # ENC-018: els textos dels correus, editables a Configuració → Ajustos (T-M00-08).
        from apps.core import texts

        from . import email_texts

        texts.register_emails(email_texts.EMAILS)

        from . import search  # ENC-153

        search.register()
