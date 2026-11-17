"""Targeta guardada per a les quotes (T-M05a-12; P-M05a-D; RN-M05a-10; CA-M05a-15). Condicional a
la P-45, punt 6: es construeix contra el proveïdor fals, que declara que la sap guardar (092).

- La targeta s'escriu i s'autentica a la pàgina del proveïdor: aquí només arriben la referència
  del proveïdor, els quatre darrers dígits i la caducitat (CA-M05a-15).
- Es dona per guardada amb la notificació verificada (`processing`), mai amb la tornada del
  navegador; la targeta es consulta al proveïdor, servidor a servidor.
- Guardar-la no cobra res: no passa per la salvaguarda del nivell 1 (és recollir el mètode).
- Una persona té com a molt una targeta activa: la nova deixa l'anterior «esborrada» (P-297,
  opció per defecte), i la preferència de la quota passa a «targeta guardada» amb la nova (P-298,
  opció per defecte; com la P-125 amb el mandat, 095).
- La referència del proveïdor no surt a cap pantalla, registre d'activitat ni correu.
"""

from django.conf import settings
from django.urls import reverse

from apps.core import audit
from apps.members.models import Member

from . import preferences
from .models import CardSetup, FeeMethod, ProviderEvent, SavedCard
from .providers import base, get_provider

STARTED = "payments.card_setup.started"
SAVED = "payments.saved_card.saved"
FAILED = "payments.card_setup.failed"
ACTOR = audit.system("payments.cards")


def start_setup(member, account) -> str:
    """Obre l'autenticació al proveïdor i torna l'adreça on el soci escriu la targeta. La vista
    ja ha comprovat el soci de la sessió i la sessió recent (RN-M05a-12)."""
    provider = get_provider()
    site = settings.PUBLIC_SITE_URL
    back = site + reverse("payments:saved_card") + "?tornada={}"
    urls = base.OrderUrls(
        notification=site + reverse("payments:provider_notification", args=[provider.code]),
        return_ok=back.format("ok"),
        return_ko=back.format("ko"),
    )
    order = provider.start_card_setup(member.person, urls)
    setup = CardSetup.objects.create(
        person=member.person,
        started_by=account,
        provider_code=provider.code,
        provider_order_id=order.external_id,
    )
    audit.record(STARTED, actor=account, target=setup)
    return order.pay_url


def setup_for(event: ProviderEvent) -> CardSetup | None:
    orders = CardSetup.objects.filter(provider_code=event.provider_code)
    return orders.filter(provider_order_id=event.order_id).exclude(provider_order_id="").first()


def settle_setup(setup: CardSetup, status: str) -> None:
    """Aplica l'estat de l'autenticació. Dins de la transacció de `process_notification`, amb la
    notificació bloquejada; una autenticació ja tancada no canvia (idempotent)."""
    setup = CardSetup.objects.select_for_update().get(pk=setup.pk)
    if status == base.PENDING or setup.status != CardSetup.Status.IN_PROGRESS:
        return
    if status != base.PAID:
        setup.status = CardSetup.Status.FAILED
        setup.save(update_fields=["status", "updated_at"])
        audit.record(FAILED, actor=ACTOR, target=setup, details={"status": status})
        return
    card = get_provider().get_card_setup(setup.provider_order_id)
    SavedCard.objects.filter(person=setup.person, status=SavedCard.Status.ACTIVE).update(
        status=SavedCard.Status.REMOVED
    )
    # Les restriccions del model rebutgen uns dígits o un mes que no ho són: tot es desfà i la
    # notificació queda en «error» al registre.
    saved = SavedCard(
        person=setup.person,
        provider_code=setup.provider_code,
        provider_card_id=card.card_ref,
        last4=card.last4,
        expiry_month=card.expiry_month,
        expiry_year=card.expiry_year,
    )
    saved.full_clean()
    saved.save()
    setup.status, setup.saved_card = CardSetup.Status.SAVED, saved
    setup.save(update_fields=["status", "saved_card", "updated_at"])
    details = {"last4": saved.last4, "expiry": f"{saved.expiry_month}/{saved.expiry_year}"}
    audit.record(SAVED, actor=ACTOR, target=saved, details=details)
    member = Member.objects.filter(
        person=setup.person,
        status__in=[Member.Status.ACTIVE, Member.Status.UNPAID],
        member_number__isnull=False,
    ).first()
    if member is not None:
        preferences.set_preference(member, FeeMethod.SAVED_CARD, by=setup.started_by)


def waiting(person) -> bool:
    """Hi ha una autenticació començada que el proveïdor encara no ha confirmat."""
    return CardSetup.objects.filter(person=person, status=CardSetup.Status.IN_PROGRESS).exists()
