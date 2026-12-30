from django.apps import AppConfig


class LicencesConfig(AppConfig):
    name = "apps.licences"
    verbose_name = "Llicències"

    def ready(self):
        from apps.core import charges, events

        from . import services

        events.subscribe(events.CHARGE_PAID, services.on_charge_paid)
        charges.register_unpayable_check(services.unpayable)  # P-1258

        # RN-M06-17 (054): la font de lectura per a la comprovació diària del 01.
        from apps.members.licence_copy import register_licence_source

        from . import events as licence_events

        register_licence_source(licence_events.read_source)

        # ENC-011 (M06-8; L-M06-06): l'exportació i l'esborrat RGPD de les llicències.
        from apps.core import privacy as core_privacy

        from . import privacy

        core_privacy.register(
            "llicencies",
            core_privacy.Module(
                export=privacy.export_personal_data,
                anonymise=privacy.anonymise,
                audit_targets=privacy.audit_targets,
                audit_reasons=privacy.audit_reasons,
                blockers=privacy.blockers,
                notes=privacy.admin_notes,
            ),
        )

        # ENC-134 (RN-M06-29): només s'obren per la vista del 06, amb C2 i la marca d'aigua.
        from apps.core import files
        from apps.core.models import PrivateFile

        from . import documents

        files.register_access_guard(PrivateFile.Kind.LICENCE_DOCUMENT, documents.can_open_file)

        # ENC-018: els textos dels correus, editables a Configuració → Ajustos (T-M00-08).
        from apps.core import texts

        from . import email_texts

        texts.register_emails(email_texts.EMAILS)
        texts.register_help(email_texts.HELP)  # ENC-172

        from . import search  # ENC-153

        search.register()
