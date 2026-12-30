from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class EquipmentConfig(AppConfig):
    name = "apps.equipment"
    verbose_name = "Material"

    def ready(self):
        from django.db.models.signals import post_save, pre_save

        from apps.activities import extensions
        from apps.core import charges, events, guest_links

        from . import (
            assignments,
            calendar,
            centre_prices,
            closing,
            costs,
            detail,
            needs,
            places,
            rental_charges,
            typical,
            views_price_rises,
        )

        # P-531 B (RN-M03-20): un lloguer que es paga quan ja és cancel·lat.
        events.subscribe(events.CHARGE_PAID, rental_charges.on_charge_paid)
        charges.register_unpayable_check(rental_charges.unpayable)  # P-1258
        # ENC-151 (b): un preu que puja, a la pàgina del convidat.
        guest_links.register_page_block(views_price_rises.guest_block)

        # RN-M09-06 (ENC-149): la fitxa de l'activitat ensenya el cost de material previst.
        extensions.register_material_forecast(costs.forecast_material_cost)

        # RN-M02-61: el preu base del centre habitual és el tercer nivell del preu d'una sortida.
        extensions.register_base_price_provider(centre_prices.base_price_for_place)

        # RN-M03-23: el centre habitual, al formulari del lloc del 02.
        extensions.register_place_section(
            extensions.PlaceSection(
                key="equipment.usual_centre",
                label=_("Centre habitual"),
                fields=places.section_fields,
                save=places.section_save,
            )
        )
        # P-M03-C: què porta i què necessita, al formulari d'inscripció.
        extensions.register_enrolment_section(
            extensions.EnrolmentSection(
                key=needs.SECTION_KEY,
                label=_("Material"),
                fields=needs.section_fields,
                save=needs.section_save,
            )
        )
        # RN-M03-17: el material típic es copia en crear l'activitat i en duplicar-la.
        post_save.connect(
            typical.on_activity_saved,
            sender="activities.Activity",
            dispatch_uid="equipment.typical.created",
        )
        pre_save.connect(
            typical.on_activity_changing,
            sender="activities.Activity",
            dispatch_uid="equipment.typical.changing",
        )
        extensions.activity_duplicated.connect(
            typical.on_activity_duplicated, dispatch_uid="equipment.typical.duplicated"
        )
        # C10, MT2 i MT7: el material assignat, a «Les meves activitats» i a la fitxa.
        extensions.register_detail_section(detail.SECTION)
        extensions.register_journey_material(detail.journey_stages)  # ENC-172
        # RN-M03-13: «material pendent» impedeix tancar l'activitat.
        extensions.register_closing_check(closing.pending_reasons)
        # RN-M03-02 (ENC-095): les peces assignades segueixen les dates de l'activitat o la sessió.
        extensions.register_date_follower(assignments.follow_dates)
        # P-1350: en canviar el tipus d'una activitat, què ha passat amb el material.
        extensions.register_type_follower(typical.follow_type)
        # ENC-165: què surt i què torna cada dia, i les peces que xoquen, al calendari del 02.
        extensions.register_calendar_material(calendar.MATERIAL)
        # RN-M03-20 i L-M03-05: una inscripció que ja no és viva o una activitat o una sessió
        # cancel·lades alliberen les peces previstes.
        post_save.connect(
            closing.on_enrolment_saved,
            sender="activities.Enrolment",
            dispatch_uid="equipment.closing.enrolment",
        )
        post_save.connect(
            closing.on_activity_saved,
            sender="activities.Activity",
            dispatch_uid="equipment.closing.activity",
        )
        post_save.connect(
            closing.on_session_saved,
            sender="activities.Session",
            dispatch_uid="equipment.closing.session",
        )

        # ENC-021: l'exportació i l'esborrat RGPD del material (L-M03-07).
        from apps.core import privacy as core_privacy

        from . import privacy

        core_privacy.register(
            "material",
            core_privacy.Module(
                export=privacy.export_personal_data,
                anonymise=privacy.anonymise,
                audit_targets=privacy.audit_targets,
                audit_reasons=privacy.audit_reasons,
                notes=privacy.admin_notes,
            ),
        )

        # ENC-018: els textos dels correus, editables a Configuració → Ajustos (T-M00-08).
        from apps.core import texts

        from . import email_texts

        texts.register_emails(email_texts.EMAILS)

        from . import search  # ENC-153

        search.register()
