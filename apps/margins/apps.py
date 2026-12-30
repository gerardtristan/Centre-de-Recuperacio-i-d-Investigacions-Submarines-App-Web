from django.apps import AppConfig


class MarginsConfig(AppConfig):
    name = "apps.margins"
    verbose_name = "Marges"

    def ready(self):
        # T-M09-02: la 04 consulta els períodes tancats del 09 abans de crear cada moviment.
        from apps.treasury import services

        from . import periods

        services.register_movement_guard(periods.closed_until)

        # T-M02-51b (RN-M02-59): el cost previst de la primera llicència inclosa al curs.
        from apps.activities import extensions

        from . import alerts, included_licence

        extensions.first_licence_included.connect(
            included_licence.on_first_licence_included, dispatch_uid="margins.included_licence"
        )

        # RN-M09-14 (P-1397): el marge baix, també en tancar les inscripcions.
        extensions.registration_closed.connect(
            alerts.on_registration_closed, dispatch_uid="margins.registration_closed"
        )

        # ENC-018 (e): els textos dels correus que s'editen des d'«Ajustos» (T-M00-08).
        from apps.core import texts

        from . import email_texts

        texts.register_emails(email_texts.EMAILS)
