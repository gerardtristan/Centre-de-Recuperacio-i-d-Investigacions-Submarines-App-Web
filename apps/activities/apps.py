from django.apps import AppConfig

CANCELLATION_TEXT = "activities.cancellation_text"  # P-988: `.course` i `.outing` (`public`)


class ActivitiesConfig(AppConfig):
    name = "apps.activities"
    verbose_name = "Activitats (cursos i sortides)"

    def ready(self):
        # ENC-170: el que ja hi ha programat, al calendari dels camps de data.
        from apps.core import dates

        from . import programmed

        dates.register_programme(programmed.days)

        # RGPD (M02-8): el nucli crida els mòduls registrats; no importa mai el 02.
        from apps.core import charges as core_charges
        from apps.core import events
        from apps.core import privacy as core_privacy

        from . import charges, privacy

        # 049 (T-M02-10): una inscripció es confirma quan el seu càrrec es paga.
        events.subscribe(events.CHARGE_PAID, charges.on_charge_paid)
        # P-1258: el càrrec d'una inscripció cancel·lada, o del seu reforç, ja no es paga.
        core_charges.register_unpayable_check(charges.unpayable)

        # Abast per objecte (T-M02-04a): «les seves sessions» i «les seves activitats».
        from apps.core.permission_catalog import SCOPE_OWN_ACTIVITIES, SCOPE_OWN_SESSIONS
        from apps.core.permissions import register_scope_check

        from . import permissions

        register_scope_check(SCOPE_OWN_SESSIONS, permissions.teaches)
        register_scope_check(SCOPE_OWN_ACTIVITIES, permissions.responsible_for)

        # RN-RP-12 (T-RP-02b): activitats i sessions a «Sense responsable».
        from apps.core import orphans as core_orphans

        from . import orphans

        core_orphans.register(orphans.orphan_rows)

        # VC-55 (addenda de la 104): la destinació de les homologacions, una agència activa.
        from apps.core import business_settings

        from . import catalogue

        business_settings.register_check(catalogue.TARGET_AGENCY_KEY, catalogue.check_target_agency)
        # VC-76 (P-1119 B): el servei de mapes d'«Obre al mapa», amb els dos marcadors.
        business_settings.register_check(catalogue.MAP_SERVICE_KEY, catalogue.check_map_service)
        # P-988 (decisió 117): un text de cancel·lació per tipus; la fila diu el nom del tipus.
        business_settings.register_family(CANCELLATION_TEXT, _kind_name)

        # RN-M02-56 (T-M02-43): amb VC-56 apagat, cap foto de carnet no s'obre.
        from apps.core import files
        from apps.core.models import PrivateFile

        from . import card_photos

        files.register_access_guard(
            PrivateFile.Kind.CERTIFICATION_PHOTO, card_photos.photos_enabled
        )
        # T-M02-20 (P-41): amb l'interruptor apagat o la foto retirada, no s'obre.
        from . import environment_photos

        files.register_access_guard(PrivateFile.Kind.ENVIRONMENT_PHOTO, environment_photos.enabled)
        # ENC-078 (P-1133 C): un adjunt retirat no s'obre.
        from . import research_documents

        files.register_access_guard(PrivateFile.Kind.RESEARCH_DOCUMENT, research_documents.can_open)
        # ENC-146: el fitxer d'un comentari només s'obre a qui veu el fil de l'activitat.
        from . import comments

        files.register_access_check(PrivateFile.Kind.ACTIVITY_FILE, comments.can_open)
        # ENC-024 (P-1050 B): retirar el consentiment d'imatges retira les fotos amb menors.
        from django.db.models.signals import post_save

        from apps.core.models import Consent

        post_save.connect(
            environment_photos.on_consent_saved, sender=Consent, dispatch_uid="activities.consent"
        )
        business_settings.register_check(
            catalogue.LICENCE_CATEGORY_KEY, catalogue.check_licence_category
        )
        business_settings.register_check(
            catalogue.HOMOLOGATION_DEPARTMENT_KEY, catalogue.check_homologation_department
        )
        from . import filings  # P-530: el tipus de la primera llicència inclosa

        business_settings.register_check(
            filings.FIRST_LICENCE_TYPE_KEY, filings.check_first_licence_type
        )

        # T-M02-04b (L-M02-05; decisió 101): qui perd el rol d'instructor surt de les sessions
        # futures, dins la mateixa transacció i a nom de qui ha retirat el rol.
        from apps.core.models import AccountRole

        post_save.connect(_on_role_saved, sender=AccountRole, dispatch_uid="activities.role_saved")

        # T-M02-21b: l'avís de la inscripció confirmada (pagada, gratuïta o oferta acceptada).
        from . import extensions, notifications

        extensions.enrolment_confirmed.connect(
            notifications.on_confirmed, dispatch_uid="activities.notifications.confirmed"
        )

        # ENC-025 (P-1052 B, decisió 128): els correus d'un convidat menor van al representant.
        from apps.members import recipients

        from . import guardians

        recipients.register_guest_guardian(guardians.latest)

        core_privacy.register(
            "activitats",
            core_privacy.Module(
                export=privacy.export,
                anonymise=privacy.anonymise,
                audit_targets=privacy.audit_targets,
                audit_reasons=privacy.audit_reasons,
                describe=privacy.describe,
                notes=privacy.admin_notes,
            ),
        )

        # ENC-018: els textos dels correus, editables a Configuració → Ajustos (T-M00-08).
        from apps.core import texts

        from . import email_texts

        texts.register_emails(email_texts.EMAILS)
        texts.register_help(email_texts.HELP)  # ENC-172

        from . import search  # ENC-153

        search.register()


def _kind_name(kind):
    from .models import Activity

    return dict(Activity.Kind.choices).get(Activity.Kind.read(kind), kind)


def _on_role_saved(sender, instance, **kwargs):
    from apps.core.models import Role

    from . import sessions

    if instance.removed_at is None or instance.role.code != Role.Code.INSTRUCTOR:
        return
    sessions.release_former_instructors(actor=instance.removed_by)
