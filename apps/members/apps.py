from django.apps import AppConfig


class MembersConfig(AppConfig):
    name = "apps.members"
    verbose_name = "Socis i carnet"

    def ready(self):
        # RGPD (T-M01-22): el M01 registra a la 00 la seva part de l'exportació i de
        # l'anonimització (contracte M01-8). La 00 no importa cap mòdul.
        from apps.core import business_settings
        from apps.core import privacy as core_privacy

        from . import (
            checks,  # noqa: F401 (registra les comprovacions d'arrencada)
            privacy,
        )
        from . import settings as member_settings

        # T-M01-52: un sol permís per al preu de tots els tipus; la fila diu el nom del tipus.
        business_settings.register_family("members.annual_fee_cents", _type_name)
        # T-M01-49: un sol permís per als quatre ajustos dels terminis.
        business_settings.register_family(member_settings.INSTALMENTS, _instalment_label)
        # P-360: els recordatoris (VC-02) no poden començar abans de l'avís de renovació.
        business_settings.register_check(
            member_settings.FEE_REMINDER_OFFSETS,
            member_settings.check_reminders,
            lock_with=(member_settings.RENEWAL_NOTICE_MONTHS,),
        )
        # T-M01-43e: i, al revés, els mesos de l'avís no poden deixar-lo després de la quota.
        business_settings.register_check(
            member_settings.RENEWAL_NOTICE_MONTHS,
            member_settings.check_notice_months,
            lock_with=(member_settings.FEE_REMINDER_OFFSETS,),
        )

        # T-M01-31 (052): la còpia de lectura de la llicència escolta els esdeveniments del 06.
        from apps.core import events

        from . import licence_copy

        for name in licence_copy.NAMES:
            events.subscribe(name, licence_copy.on_licence_event)
        # Decisió 119 (T-DX-227b): el càrrec del carnet físic pagat marca la comanda com a pagada.
        from . import physical_cards

        events.subscribe(events.CHARGE_PAID, physical_cards.on_charge_paid)
        business_settings.register_check(
            member_settings.PHYSICAL_CARD_DEPARTMENT, physical_cards.check_department
        )

        # ENC-019 (RN-M01-78): els correus de la 00 a una persona sense compte (l'enllaç per
        # pagar, la resposta a l'esborrat) segueixen la regla del destinatari del 01. ENC-025: també
        # els d'un convidat; un menor de 14 anys sense representant registrat no en rep cap.
        from apps.core import mail

        from . import recipients

        mail.register_recipient(recipients.email_for)

        # ENC-153 i 155: el títol de la fitxa, per a les pantalles obertes, amb P4, com la fitxa.
        from apps.core import page_titles

        from . import roster

        page_titles.register(
            "administration:member_detail", (((roster.LIST, False),),), roster.page_title, "user"
        )

        core_privacy.register(
            "socis",
            core_privacy.Module(
                export=privacy.export_personal_data,
                anonymise=privacy.anonymise,
                audit_targets=privacy.audit_targets,
                economic_reasons=privacy.economic_reasons,
                describe=privacy.describe,
                notes=privacy.admin_notes,
            ),
        )


def _type_name(code):
    from .models import MembershipType

    return MembershipType.objects.filter(code=code).values_list("name", flat=True).first() or code


def _instalment_label(suffix):
    from django.utils.translation import gettext as _

    labels = {
        "enabled": _("activat"),
        "total_cents": _("import total (ja no es fa servir: és la quota més el recàrrec)"),
        "surcharge_cents": _("recàrrec"),
        "unpaid_candidate_days": _(
            "dies després del venciment per proposar l'impagat (quota anual i terminis)"
        ),
    }
    return labels.get(suffix, suffix)
