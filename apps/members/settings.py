"""Valors del 01 que són ajustos (T-M01-32; addenda de la 055 i ampliació de la 091).

Cada funció llegeix el valor vigent a la data donada (avui, si no se'n dona cap) amb la peça
comuna (`apps.core.business_settings`): cap valor de negoci al codi (RN-M01-46 i RN-M01-106).
La pantalla és la comuna (apartat «members»). Les claus les crea `members/0022`; els permisos,
el catàleg i `core/0046`.
"""

from django.core.exceptions import ValidationError
from django.utils.translation import ngettext

from apps.core import business_settings
from apps.core.models import Setting

FEE_REMINDER_OFFSETS = "members.fee_reminder_offsets"  # VC-02 (091)
CARD_BACK_TEXT = "members.card_back_text"  # VC-03
CLASSIC_MEMBER_YEARS = "members.classic_member_years"  # VC-04 (0 = sense insígnia)
SUPPLEMENT_DUE_DAYS = "members.type_change_supplement_due_days"  # VC-53 (091)
# T-M01-43e (P-399): mesos de l'avís de renovació abans de la renovació (abans, l'entorn).
RENEWAL_NOTICE_MONTHS = "members.renewal_notice_months"
# T-M01-49 (097, P-61): pagament a terminis, una família amb un sol permís (`members/0024`).
INSTALMENTS = "members.instalments"
INSTALMENTS_ENABLED = f"{INSTALMENTS}.enabled"
# T-DX-228 (P-991, opció A): ja no es fa servir; el total és la quota més el recàrrec. La fila
# es queda (té historial): treure-la és esborrar dades.
INSTALMENTS_TOTAL = f"{INSTALMENTS}.total_cents"
INSTALMENTS_SURCHARGE = f"{INSTALMENTS}.surcharge_cents"  # provisional: falta la junta (097)
INSTALMENTS_UNPAID_DAYS = f"{INSTALMENTS}.unpaid_candidate_days"  # també la quota anual (P-400)
# T-M02-62 (P-895, decisió 113): cerques del selector per compte i hora (`members/0027`).
PEOPLE_SEARCH_PER_HOUR = "members.people_search_per_hour"
# T-DX-229 (P-989, opció A): on és el rebut de la quota i quins pagaments tenen factura.
INVOICES_RECEIPT_NOTICE = "members.invoices_receipt_notice"
# T-DX-229 (P-993, opció A): interruptor apagat fins que respongui la junta.
EXEMPT_FULL_RIGHTS_BLOCKED = "members.exempt_full_rights_blocked"
# Decisió 119 (T-DX-227b): número de carnet i carnet físic (`members/0031`, permisos `core/0104`).
PHYSICAL_CARD_ENABLED = "members.cards.physical_and_number_enabled"  # apagat
PHYSICAL_CARD_PRICE = "members.cards.physical_price_cents"  # 0: «També físic» no surt
PHYSICAL_CARD_DAYS = "members.cards.physical_delivery_days"
PHYSICAL_CARD_DEPARTMENT = "members.cards.physical_department"  # buit: «General»
# T-DX-267 (P-941 A, decisió 120): anys bloquejades les dades del perfil després de la baixa i
# l'interruptor de l'anonimització al cap del termini (apagat: RGPD, D2). `members/0032`.
LEFT_PROFILE_LOCK_YEARS = "members.left_profile_lock_years"
LEFT_PROFILE_ANONYMISE_ENABLED = "members.left_profile_anonymise_enabled"
DETAIL_ROWS = "members.detail_rows"  # VC-80 (ENC-123): files de cada secció de la fitxa del soci


def price_key(membership_type) -> str:
    """VC-01 (RN-M01-45): un ajust per tipus, amb versions i data d'entrada en vigor."""
    return f"members.annual_fee_cents.{membership_type.code}"


def annual_fee_cents(membership_type, at=None) -> int:
    """Preu del tipus vigent a la data `at` (RN-M01-13 i 45). Una quota creada no el torna a
    llegir: el seu càrrec guarda l'import."""
    try:
        return business_settings.get(price_key(membership_type), at)
    except Setting.DoesNotExist:
        # Només un tipus creat sense la pantalla (als tests): la pantalla de tipus (T-M01-52)
        # crea l'ajust amb el tipus, i fa servir el preu inicial del tipus.
        return membership_type.annual_fee_cents


def fee_reminder_offsets() -> list[int]:
    """RN-M01-14 i 106: dies respecte del venciment, en ordre."""
    return sorted(business_settings.get(FEE_REMINDER_OFFSETS))


def renewal_notice_months() -> int:
    """T-M01-43 (CA-M01-70): l'avís de renovació surt aquests mesos abans (d'1 a 6, P-399)."""
    return business_settings.get(RENEWAL_NOTICE_MONTHS)


def check_reminders(offsets, months=None) -> None:
    """P-360, opció B: la quota es genera el dia del primer recordatori, i l'avís de renovació
    (T-M01-43, `renewal_notice_months` abans) ha de sortir abans. Un mes en té com a mínim 28
    dies. La registra `apps.MembersConfig.ready` per a VC-02 i, amb `check_notice_months`, per
    als mesos de l'avís (T-M01-43e): tant si es canvien els dies com els mesos."""
    months = renewal_notice_months() if months is None else months
    limit = months * 28
    if -min(offsets) > limit:
        message = ngettext(
            "El primer recordatori pot ser com a màxim %(days)s dies abans del venciment: "
            "l'avís de renovació, %(months)s mes abans, ha de sortir abans que es generi la "
            "quota.",
            "El primer recordatori pot ser com a màxim %(days)s dies abans del venciment: "
            "l'avís de renovació, %(months)s mesos abans, ha de sortir abans que es generi la "
            "quota.",
            months,
        )
        raise ValidationError(message % {"days": limit, "months": months})


def check_notice_months(months) -> None:
    """T-M01-43e: amb menys mesos, l'avís no pot quedar després del primer recordatori vigent
    (P-360). El mínim d'1 mes és el de l'ajust (substitueix la comprovació d'arrencada E002)."""
    check_reminders(fee_reminder_offsets(), months)


def supplement_due_days() -> int:
    return business_settings.get(SUPPLEMENT_DUE_DAYS)


def card_back_text() -> str:
    return business_settings.get(CARD_BACK_TEXT)


def classic_member_years() -> int:
    return business_settings.get(CLASSIC_MEMBER_YEARS)


def instalments_enabled() -> bool:
    return business_settings.get(INSTALMENTS_ENABLED)


def instalments_total_cents(fee_cents: int) -> int:
    """Import dels tres terminis: la quota més el recàrrec (T-DX-228; P-991, opció A)."""
    return fee_cents + business_settings.get(INSTALMENTS_SURCHARGE)


def instalments_unpaid_days() -> int:
    return business_settings.get(INSTALMENTS_UNPAID_DAYS)


def people_search_per_hour() -> int:
    return business_settings.get(PEOPLE_SEARCH_PER_HOUR)


def invoices_receipt_notice() -> str:
    return business_settings.get(INVOICES_RECEIPT_NOTICE)


def exempt_full_rights_blocked() -> bool:
    return business_settings.get(EXEMPT_FULL_RIGHTS_BLOCKED)


def left_profile_lock_years() -> int:
    return business_settings.get(LEFT_PROFILE_LOCK_YEARS)


def left_profile_anonymise_enabled() -> bool:
    return business_settings.get(LEFT_PROFILE_ANONYMISE_ENABLED)
