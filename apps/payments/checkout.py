"""Començar un pagament (T-M05b-04; P-M05b-A i B, pas 2; M05b-8; RN-M05b-02, 04 i 07).

Targeta, Bizum i transferència (T-M05b-06; P-M05b-C, passos 1 i 2), amb un compte o amb un enllaç
de convidat (T-M05b-08; decisió 021, RN-33 de la 00): les mateixes regles per a tots dos. Aquí no
es dona mai res per pagat: «pagat» només arriba amb la notificació verificada del proveïdor, amb
l'estat de l'ordre que el proveïdor torna (RN-M05b-05; T-M05b-05) o, per a la transferència, amb
la conciliació de la 04 (`transfers`)."""

import functools
import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.accounts.models import Account
from apps.core import audit, business_settings, charges, guest_links, mail
from apps.core.models import Charge, GuestLink, OutgoingEmail, Person
from apps.members import recipients
from apps.members.models import Member
from apps.treasury import reconciliation
from apps.treasury import services as treasury

from . import attempts, processing
from .guards import charges_allowed, ensure_charges_allowed
from .models import (
    FeePaymentPreference,
    PaymentAttempt,
    ReviewCode,
    SavedCard,
    SavedCardAttempt,
    SavedCardNotice,
    SavedCardPreNotice,
)
from .providers import enabled_capabilities, get_provider, switch_key
from .providers.base import OrderUrls, ProviderError

# Què ha de fer la pantalla amb `PaymentStart.url`: enviar-hi el navegador o incrustar-la.
REDIRECT = "redirect"
IFRAME = "iframe"
TRANSFER_DETAILS = "transfer_details"  # la pantalla mostra l'IBAN, l'import i la referència

# On torna el navegador en sortir del proveïdor: la pantalla de pagament del càrrec (M05b-8,
# «Rutes»; `payments:charge`).
RETURN_PATH = "/socis/pagaments/{charge}/?tornada={result}"
# El convidat torna a la seva pantalla, sense cap identificador (`payments:guest_charge`).
GUEST_RETURN_PATH = "/pagaments/convidat/?tornada={result}"

S = PaymentAttempt.Status
BIZUM = PaymentAttempt.Method.BIZUM
SAVED_CARD = PaymentAttempt.Method.SAVED_CARD
TRANSFER = PaymentAttempt.Method.TRANSFER
logger = logging.getLogger(__name__)

# Estats que veu el soci (M05b-5, «Estats visibles»), i «tancat» per a un càrrec anul·lat o
# retornat, que no es paga des d'aquesta pantalla. «No confirmat a temps» (RN-M05b-07) és un
# Bizum en curs que la pantalla ja no espera: l'intent continua en curs fins que el proveïdor el
# tanqui, i una confirmació que arribi tard es processa com qualsevol altra.
PENDING, IN_PROGRESS, PAID, FAILED, CLOSED = "pending", "in_progress", "paid", "failed", "closed"
TIMED_OUT = "timed_out"
# P-1249 (A; decisió 132): «No tornis a pagar: ho revisem». Un intent «a revisar», de qualsevol
# mètode, potser ja s'ha cobrat: cap botó ni intent nou fins que el tresorer el decideixi. També una
# targeta sense confirmació del banc passats els minuts de l'ajust, amb la P-982 encesa.
CARD_REVIEW = "card_review"
CARD = PaymentAttempt.Method.CARD
CARD_REVIEW_ENABLED = "payments.card_unconfirmed_review_enabled"  # D2: apagat
CARD_REVIEW_MINUTES = "payments.card_unconfirmed_minutes"
# Val per a qualsevol motiu de la revisió; el diuen totes les pantalles de qui paga (MAN-65). Amb
# un import cobrat que no és el del càrrec, el text del propietari (MAN-64, decisió 133).
REVIEW_TEXT = gettext_lazy(
    "Tenim un pagament per comprovar. No tornis a pagar: ho revisem i t'avisem."
)
OTHER_AMOUNT_TEXT = gettext_lazy(
    "Hem rebut un import diferent del que tocava. El tresorer ho està revisant. No tornis a "
    "pagar: t'avisarem."
)


class NotOwnCharge(attempts.ChargeNotPayable):
    """M05b-4, «per objecte»: cadascú només paga els seus càrrecs, i amb un compte actiu."""


@dataclass(frozen=True)
class PaymentStart:
    """El que necessita la pantalla per continuar. Cap dada de targeta: la targeta s'escriu a
    la pàgina o al camp del proveïdor (CA-M05b-01). La transferència porta l'IBAN del club i la
    referència del càrrec (M05b-8; CA-M05b-10)."""

    attempt_id: int
    kind: str
    amount_cents: int
    url: str | None = None
    reference: str | None = None
    club_iban: str | None = None


@dataclass(frozen=True)
class PaymentStatus:
    state: str
    attempt: PaymentAttempt | None  # l'últim intent, si n'hi ha


def payment_status(charge: Charge) -> PaymentStatus:
    """`payments.payment_status`: el que diu la base de dades, mai el navegador (RN-M05b-05).
    Un intent abandonat torna el càrrec a «pendent»; un de fallit o caducat, a «fallit»."""
    stored = Charge.objects.get(pk=charge.pk)
    tries = list(stored.attempts.order_by("-created_at", "-pk"))
    last = tries[0] if tries else None
    if stored.status == Charge.Status.PAID:
        return PaymentStatus(PAID, last)
    if stored.status != Charge.Status.PENDING:
        return PaymentStatus(CLOSED, last)
    status = last.status if last else None
    if review := _under_review(tries):
        return PaymentStatus(CARD_REVIEW, review)
    closed = bool(charges.unpayable([stored.pk]))  # P-1258: només s'espera el que ja és en curs
    if status == S.IN_PROGRESS and _timed_out(last) and not closed:
        return PaymentStatus(TIMED_OUT, last)
    if status in (S.IN_PROGRESS, S.SENT_TO_BANK) and not (closed and last.method == TRANSFER):
        return PaymentStatus(IN_PROGRESS, last)
    if closed:
        return PaymentStatus(CLOSED, last)
    if status in (S.FAILED, S.EXPIRED):
        return PaymentStatus(FAILED, last)
    return PaymentStatus(PENDING, last)


def can_ask_to_pay(charge: Charge) -> bool:
    """Si ara es pot demanar a qui paga que ho faci (un avís o un correu): el càrrec es deu i cap
    altre cobrament no és en curs ni «a revisar». Una transferència només anunciada no compta."""
    status = payment_status(charge)
    if status.state in (IN_PROGRESS, TIMED_OUT):
        return status.attempt.method == TRANSFER
    return status.state in (PENDING, FAILED)


def under_review(charge_ids) -> dict:
    """{càrrec: el text per a qui paga} dels càrrecs pendents amb un pagament «a revisar»: cap
    pantalla no n'ofereix pagar-los (P-1249, MAN-65). La regla de `payment_status`, amb una sola
    consulta per a tota una llista."""
    tries = defaultdict(list)
    for attempt in PaymentAttempt.objects.filter(
        charge__in=charge_ids,
        charge__status=Charge.Status.PENDING,
        status__in=(S.TO_REVIEW, S.IN_PROGRESS),
    ).order_by("-created_at", "-pk"):
        tries[attempt.charge_id].append(attempt)
    reviews = {pk: _under_review(own) for pk, own in tries.items()}
    return {pk: review_text(attempt) for pk, attempt in reviews.items() if attempt}


def review_text(attempt: PaymentAttempt) -> str:
    return OTHER_AMOUNT_TEXT if attempt.review_code == ReviewCode.AMOUNT else REVIEW_TEXT


def _timed_out(attempt: PaymentAttempt) -> bool:
    """RN-M05b-07: un Bizum que fa més minuts dels que espera la pantalla (VC-17) que espera la
    confirmació. Valen els minuts desats a l'intent en obrir-lo (RN-M05b-24)."""
    if attempt.method != BIZUM:
        return False
    return attempt.created_at <= timezone.now() - timedelta(minutes=attempt.ui_timeout_minutes)


def _under_review(tries) -> PaymentAttempt | None:
    """P-1249 (A): dels intents d'un càrrec, el que està «a revisar», encara que després n'hi hagi
    un altre; val sempre. O, amb la P-982 encesa, la targeta «en curs» des de fa més minuts dels de
    l'ajust (l'escombrada encara no hi ha passat)."""
    tries = list(tries)
    review = next((attempt for attempt in tries if attempt.status == S.TO_REVIEW), None)
    return review or next((attempt for attempt in tries if _card_unconfirmed(attempt)), None)


def _card_unconfirmed(attempt: PaymentAttempt) -> bool:
    if attempt.method != CARD or attempt.status != S.IN_PROGRESS:
        return False
    return business_settings.get(CARD_REVIEW_ENABLED) and attempt.created_at <= _card_limit()


def _card_limit():
    return timezone.now() - timedelta(minutes=business_settings.get(CARD_REVIEW_MINUTES))


def review_unconfirmed_cards() -> int:
    """P-982 (opció A): l'escombrada de la cua. Amb l'interruptor encès, cada intent amb targeta
    «en curs» de fa més minuts dels de l'ajust passa a «a revisar», amb el motiu i l'avís al
    tresorer (`processing.mark_for_review`). Cap reintent ni cap diner: una notificació que arribi
    després es tracta com la de qualsevol intent «a revisar» (`processing.settle`). Torna quants."""
    if not business_settings.get(CARD_REVIEW_ENABLED):
        return 0
    minutes = business_settings.get(CARD_REVIEW_MINUTES)
    reason = _(
        "Pagament amb targeta sense confirmació del banc passats %(minutes)s minuts. Comprova "
        "l'ordre al proveïdor abans de decidir; al soci se li ha dit que no torni a pagar."
    ) % {"minutes": minutes}
    stale = PaymentAttempt.objects.filter(method=CARD, status=S.IN_PROGRESS)
    done = 0
    for pk, charge_id in stale.filter(created_at__lte=_card_limit()).values_list("pk", "charge_id"):
        try:
            with transaction.atomic():
                # El càrrec i després l'intent, com `processing.settle`: una notificació espera.
                Charge.objects.select_for_update().get(pk=charge_id)
                attempt = PaymentAttempt.objects.select_for_update().get(pk=pk)
                if attempt.status != S.IN_PROGRESS:
                    continue
                processing.mark_for_review(attempt, None, reason)
                done += 1
        except Exception:  # un error en un intent no atura els altres; es torna a provar
            logger.exception("No s'ha pogut deixar a revisar l'intent %s", pk)
    return done


def transfer_iban() -> str:
    """L'IBAN del club per pagar per transferència (RN-T03; VC-09, `CLUB_IBAN_TRANSFERENCIES`),
    sense espais. Buit: la transferència no s'ofereix ni es pot començar (falla tancada)."""
    return "".join(settings.CLUB_IBAN_TRANSFERENCIES.split()).upper()


def _start_transfer(charge: Charge, actor, payer: dict) -> PaymentStart:
    """P-M05b-C, passos 1 i 2: l'intent queda «en curs» esperant l'extracte; no hi ha
    notificació. La referència és la del càrrec, que no canvia (RN-T20)."""
    iban = transfer_iban()
    if not iban:
        raise attempts.MethodNotAllowed(TRANSFER)
    if _in_progress(charge):
        raise attempts.AttemptInProgress
    attempt = attempts.create_attempt(charge, TRANSFER, **payer)
    attempt = attempts.transition(attempt, S.IN_PROGRESS, by=actor)
    return PaymentStart(
        attempt_id=attempt.pk,
        kind=TRANSFER_DETAILS,
        amount_cents=attempt.amount_cents,
        reference=treasury.transfer_reference(charge),
        club_iban=iban,
    )


def _owns(actor, charge) -> bool:
    if isinstance(actor, GuestLink):
        return _link_works(actor, charge)
    return isinstance(actor, Account) and actor.is_active and actor.person_id == charge.person_id


def _link_works(link: GuestLink, charge) -> bool:
    """V-02 i CA-02.2: l'enllaç només dona accés al seu càrrec i només mentre funciona. Es torna
    a llegir: un enllaç revocat o substituït fa un moment ja no obre cap intent nou (RN-31)."""
    stored = GuestLink.objects.select_related("person").filter(pk=link.pk).first()
    return (
        stored is not None
        and stored.charge_id == charge.pk
        and stored.person_id == charge.person_id
        and stored.is_live()
        and stored.person.status == Person.Status.ACTIVE
    )


def _payer(actor) -> tuple[object, dict]:
    """L'actor del registre i qui obre l'intent: el compte, o l'enllaç del convidat (que no té
    compte; al registre, «convidat» amb l'identificador intern de l'enllaç, CA-14.6)."""
    if isinstance(actor, GuestLink):
        return guest_links.actor(actor), {"guest_link": actor}
    return actor, {"started_by": actor}


def _ask_about_open_order(charge: Charge, method: str) -> None:
    """RN-M05b-04 i 07: l'ordre d'un Bizum que la pantalla ja no espera, o d'una targeta que es vol
    reprendre (P-83), només la tanca el proveïdor. Abans d'obrir res, se li pregunta l'estat de
    l'ordre i s'aplica com fa la xarxa de seguretat (`processing.settle`): caducada o denegada,
    l'intent es tanca i se'n pot obrir un altre; pagada, el càrrec queda pagat; encara oberta, la
    targeta es reprèn i el Bizum s'espera (`AttemptInProgress`). Fora de la transacció de
    `start_payment`, perquè el que es tanqui quedi fet encara que el nou intent no es pugui obrir.
    Si el proveïdor no respon, no canvia res."""
    attempt = (
        PaymentAttempt.objects.filter(charge=charge, status=S.IN_PROGRESS)
        .exclude(provider_order_id="")
        .first()
    )
    if attempt is None or _under_review(charge.attempts.all()):
        return
    if not _timed_out(attempt) and not attempt.method == method == CARD:
        return
    try:
        provider = get_provider()
        if provider.code == attempt.provider_code:
            processing.settle(attempt, provider.get_order(attempt.provider_order_id))
    except Exception:
        logger.exception("No s'ha pogut consultar l'ordre de l'intent %s", attempt.pk)


def _open_card(charge, provider, capabilities) -> PaymentAttempt | None:
    """P-83 (B; decisió 131): l'intent amb targeta a mitges que es reprèn a la mateixa ordre, sense
    intent ni ordre nous. Només si el proveïdor ho permet i l'import del càrrec no ha canviat."""
    if not capabilities.resume_order:
        return None
    waiting = PaymentAttempt.objects.filter(charge=charge, status=S.IN_PROGRESS, method=CARD)
    waiting = waiting.filter(provider_code=provider.code, amount_cents=charge.amount_cents)
    return waiting.exclude(provider_order_id="").first()


def _in_progress(charge) -> bool:
    """Un intent que encara es pot cobrar; els «a revisar» els atura abans `_under_review`."""
    return PaymentAttempt.objects.filter(charge=charge, status__in=attempts.IN_FLIGHT).exists()


def _urls(provider, charge, guest: bool) -> OrderUrls:
    site = settings.PUBLIC_SITE_URL
    back = site + (GUEST_RETURN_PATH if guest else RETURN_PATH)
    return OrderUrls(
        notification=site + reverse("payments:provider_notification", args=[provider.code]),
        return_ok=back.format(charge=charge.pk, result="ok"),
        return_ko=back.format(charge=charge.pk, result="ko"),
    )


def start_payment(charge: Charge, method: str, actor) -> PaymentStart:
    """`payments.start_payment`: obre l'intent i, al servidor, l'ordre del proveïdor amb
    l'import desat del càrrec i la clau d'idempotència de l'intent (RN-M05b-02). No rep cap
    import: no hi ha manera de passar-n'hi un.

    `actor`: el compte que paga, actiu i de la persona del càrrec, o l'enllaç de convidat del
    càrrec mentre funciona (T-M05b-08).

    Una targeta a mitges es reprèn: torna el mateix intent i la mateixa ordre (P-83).

    Errors: `MethodNotAllowed`, `NotOwnCharge` i `ChargeNotPayable`, `AttemptInProgress`
    (RN-M05b-04: el nou s'espera; `PaymentUnderReview`, si és «a revisar»),
    `LiveChargesNotAllowed` i els altres `ProviderError`. Amb qualsevol error no en queda res: ni
    intent ni ordre que algú pugui pagar."""
    # Nivell 1: tampoc cap transferència, que també és un cobrament real (RN-M05a-11). Abans de
    # la transacció, perquè la negativa quedi al registre (CA-M05a-09).
    ensure_charges_allowed("start_payment")
    if method not in attempts.SCREEN_METHODS:
        raise attempts.MethodNotAllowed(method)
    if _owns(actor, charge):
        _ask_about_open_order(charge, method)
    with transaction.atomic():
        # El càrrec queda bloquejat fins al final: dues peticions alhora van una darrere l'altra
        # i, mentre es parla amb el proveïdor, ningú no pot pagar ni anul·lar el càrrec.
        stored = Charge.objects.select_for_update().get(pk=charge.pk)
        if not _owns(actor, stored):
            raise NotOwnCharge
        by, payer = _payer(actor)
        if _under_review(stored.attempts.all()):
            raise attempts.PaymentUnderReview  # «No tornis a pagar: ho revisem»
        if charges.unpayable([stored.pk]):  # P-1258: allò que pagava s'ha cancel·lat
            raise attempts.ChargeNotPayable
        if method == TRANSFER:
            return _start_transfer(stored, by, payer)
        provider = get_provider()
        capabilities = enabled_capabilities()  # P-131: també el que el club té actiu
        if not getattr(capabilities, method, False):
            raise attempts.MethodNotAllowed(method)
        attempts.abandon_waiting_transfer(stored, by)
        resumed = _open_card(stored, provider, capabilities) if method == CARD else None
        if resumed is None:
            if _in_progress(stored):
                raise attempts.AttemptInProgress
            attempt = attempts.create_attempt(stored, method, **payer)
            # Primer «en curs», que ocupa l'únic lloc del càrrec (índex únic), i després l'ordre:
            # si l'índex atura l'intent, el proveïdor no arriba a rebre res.
            attempt = attempts.transition(attempt, S.IN_PROGRESS, by=by)
        else:
            attempt = resumed
        guest = isinstance(actor, GuestLink)
        order = provider.create_order(
            stored, method, _urls(provider, stored, guest), attempt.idempotency_key
        )
        if resumed is None:
            attempt.provider_code = provider.code
            attempt.provider_order_id = order.external_id
            attempt.expires_at = order.expires_at
            attempt.save(
                update_fields=["provider_code", "provider_order_id", "expires_at", "updated_at"]
            )
            details = {"provider": provider.code, "order": order.external_id}
            audit.record("payments.order_created", actor=by, target=attempt, details=details)
        elif order.external_id != attempt.provider_order_id:
            # Mai dues ordres per pagar: sense la seva adreça, la nova no la pot pagar ningú.
            raise ProviderError("El proveïdor no ha tornat la mateixa ordre.")
    return PaymentStart(
        attempt_id=attempt.pk,
        kind=IFRAME if capabilities.embedded_field else REDIRECT,
        amount_cents=attempt.amount_cents,
        url=order.pay_url,
    )


class CardNotUsable(attempts.ChargeNotPayable):
    """La targeta guardada no pot cobrar aquesta quota; `case` diu per què (`OUTCOMES`)."""

    def __init__(self, case: str):
        super().__init__(case)
        self.case = case


class AlreadyAttempted(attempts.ChargeNotPayable):
    """La quota ja té un intent amb la targeta guardada (els reintents són de la T-M05b-24)."""


class NotAnnounced(attempts.ChargeNotPayable):
    """El soci no ha rebut l'avís previ d'aquest cobrament, o encara no és el dia que diu."""


SAVED_CARD_ACTOR = processing.SAVED_CARD_ACTOR
AUTHENTICATION = processing.OUTCOMES["authentication"]
NOT_PENDING = gettext_lazy("La quota ha deixat d'estar pendent abans de cobrar-la.")
AMOUNT_CHANGED = processing.OUTCOMES["amount_changed"]
# Per què una targeta guardada no cobra una quota: els motius, i qui s'avisa, són a
# `processing.OUTCOMES` (T-M05b-15b).
CARD_CLOSED, NOT_MEMBER, PREFERENCE, PROVIDER, NOT_FEE, TRANSFER_WAITING, OTHER_PERSON = (
    "card_closed", "not_member", "preference", "provider", "not_fee", "transfer_waiting",
    "other_person",
)  # fmt: skip
ARREARS, OPEN_FAILED, PENDING_MEMBER = "arrears", "open_failed", "pending_member"
SAVED_CARD_OFF = "saved_card_off"  # P-403 (opció B): el club ha aturat la targeta guardada
# P-302: dies des del venciment que una quota es cobra fora de sessió (7 [A validar: tresorer]).
WINDOW = "payments.saved_card_charge_window_days"
# P-302 (opció B): dies abans del cobrament que surt l'avís previ (5 [A validar: tresorer]).
PRENOTICE_DAYS = "payments.saved_card_notice_days"
PRENOTICE_TEMPLATE = "avis-previ-targeta"
PRENOTICE_QUEUED = "payments.saved_card.prenotice"
# Enviat abans del dia que diu: un correu que surt tard no avisa de res.
_ANNOUNCED = Q(email__status=OutgoingEmail.Status.SENT, email__sent_at__date__lt=F("charge_on"))


def _expired(card: SavedCard, today) -> bool:
    if card.expiry_year is None or card.expiry_month is None:
        return False
    return (card.expiry_year, card.expiry_month) < (today.year, today.month)


def _unusable(card: SavedCard | None, charge: Charge, provider, today) -> str | None:
    """Per què la targeta no pot cobrar la quota (un cas d'`OUTCOMES`), o None si pot: la targeta
    activa i no caducada, del proveïdor, de la preferència «targeta guardada» d'un soci actiu o
    impagat (un de pendent, no: P-309, opció per defecte), per a una quota anual seva, amb la
    targeta guardada activa al club (P-403)."""
    fee = getattr(charge, "annual_fee", None)
    if fee is None:
        return NOT_FEE
    if fee.member.status == Member.Status.PENDING:
        return PENDING_MEMBER  # P-309 (opció per defecte «no»): paga la quota que l'activa
    if fee.member.status not in (Member.Status.ACTIVE, Member.Status.UNPAID):
        return NOT_MEMBER
    if card is None:
        return PREFERENCE
    if not FeePaymentPreference.objects.filter(
        member_id=fee.member_id, method=SAVED_CARD, saved_card=card
    ).exists():
        return PREFERENCE
    if not business_settings.get(switch_key("tokenization")):
        return SAVED_CARD_OFF
    if card.provider_code != provider.code:
        return PROVIDER
    if card.person_id != charge.person_id:
        return OTHER_PERSON
    if card.status != SavedCard.Status.ACTIVE or _expired(card, today):
        return CARD_CLOSED
    return None


def _prenotices(charge: Charge, card: SavedCard):
    """Els avisos previs d'aquest cobrament: el mateix càrrec, la mateixa targeta i l'import."""
    return SavedCardPreNotice.objects.filter(
        charge=charge, card=card, amount_cents=charge.amount_cents
    )


def _open_saved_card_attempt(charge: Charge, card: SavedCard | None, provider, today):
    """Primera transacció, amb el càrrec i la targeta bloquejats: les comprovacions i l'intent «en
    curs» amb l'ordre que tindrà al proveïdor, desat abans de cobrar (la notificació el troba)."""
    by = audit.system(SAVED_CARD_ACTOR)
    with transaction.atomic():
        stored = Charge.objects.select_for_update().get(pk=charge.pk)
        if card is not None:
            card = SavedCard.objects.select_for_update().filter(pk=card.pk).first()
        # Primer, si potser ja s'ha pagat: no es cobra ni es diu al soci que no s'ha pogut cobrar.
        if attempts.uncollectable([stored.pk]):
            if stored.attempts.filter(status=S.IN_PROGRESS, method=TRANSFER).exists():
                raise CardNotUsable(TRANSFER_WAITING)
            raise attempts.AttemptInProgress
        if case := _unusable(card, stored, provider, today):
            raise CardNotUsable(case)  # la causa real va abans que els arreus
        if stored.annual_fee.due_on < today - timedelta(days=business_settings.get(WINDOW)):
            raise CardNotUsable(ARREARS)
        if SavedCardAttempt.objects.filter(attempt__charge=stored, reached_provider=True).exists():
            raise AlreadyAttempted
        if not _prenotices(stored, card).filter(_ANNOUNCED, charge_on__lte=today).exists():
            raise NotAnnounced  # RN-M05b-20: sense avís enviat, no es cobra
        attempt = attempts.create_attempt(stored, SAVED_CARD)
        attempt = attempts.transition(attempt, S.IN_PROGRESS, by=by)
        attempt.provider_code = provider.code
        attempt.provider_order_id = provider.saved_card_order_id(attempt.idempotency_key)
        attempt.save(update_fields=["provider_code", "provider_order_id", "updated_at"])
        SavedCardAttempt.objects.create(attempt=attempt, card=card)
        return attempt, card


def _charge(attempt: PaymentAttempt, card: SavedCard, provider) -> PaymentAttempt:
    """Segona transacció (bloqueig càrrec → intent, com `settle`): si la quota ja no és pendent o
    l'import ha canviat, es tanca sense cobrar; si no, es cobra amb el càrrec bloquejat. Si el banc
    demana autenticació (P-303), es tanca de seguida i l'adreça no es desa enlloc."""
    by = audit.system(SAVED_CARD_ACTOR)
    with transaction.atomic():
        charge = Charge.objects.select_for_update().get(pk=attempt.charge_id)
        attempt = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
        if attempt.status != S.IN_PROGRESS:
            return attempt
        if charge.status != Charge.Status.PENDING or charge.amount_cents != attempt.amount_cents:
            # No arriba al proveïdor: no bloqueja la quota, que es torna a provar l'endemà.
            SavedCardAttempt.objects.filter(attempt=attempt).update(reached_provider=False)
            if charge.status != Charge.Status.PENDING:
                return attempts.transition(attempt, S.ABANDONED, by=by, reason=str(NOT_PENDING))
            attempt = attempts.transition(attempt, S.ABANDONED, by=by, reason=str(AMOUNT_CHANGED))
            processing.saved_card_outcome(charge, "amount_changed", card=card)
            return attempt
        order = provider.charge_saved_card(charge, card, attempt.idempotency_key)
        details = {"provider": attempt.provider_code, "order": order.external_id, "card": card.pk}
        audit.record("payments.order_created", actor=by, target=attempt, details=details)
        if order.external_id != attempt.provider_order_id:
            attempt.provider_order_id = order.external_id  # la seva notificació el trobarà
            attempt.save(update_fields=["provider_order_id", "updated_at"])
            if not order.pay_url:
                processing.saved_card_outcome(
                    charge, "unexpected_order", card=card, attempt=attempt
                )
                attempt.refresh_from_db()  # «a revisar»: cap notificació no el pagarà
        if order.pay_url:
            attempt = attempts.transition(attempt, S.ABANDONED, by=by, reason=str(AUTHENTICATION))
            processing.saved_card_outcome(charge, "authentication", card=card)
    return attempt


def charge_saved_card(
    charge: Charge, card: SavedCard | None, *, provider=None, today=None
) -> PaymentAttempt:
    """Cobra una quota amb la targeta guardada, sense el soci (RN-M05b-20); «pagat» només arriba
    amb la notificació. Errors: `CardNotUsable`, `AlreadyAttempted`, `AttemptInProgress`,
    `LiveChargesNotAllowed` i els del proveïdor (l'intent queda per a la xarxa de seguretat)."""
    ensure_charges_allowed("charge_saved_card")  # abans de cap transacció (CA-M05a-09)
    provider = provider or get_provider()
    try:
        attempt, card = _open_saved_card_attempt(
            charge, card, provider, today or timezone.localdate()
        )
    except ProviderError:  # per exemple, sense `saved_card_order_id`: no s'obre res
        _not_charged(charge, card, OPEN_FAILED)  # un sol avís per càrrec i targeta
        raise
    try:
        return _charge(attempt, card, provider)
    except ProviderError as error:
        # L'intent conserva la seva ordre, «en curs»: la xarxa de seguretat la consulta.
        try:
            with transaction.atomic():
                locked = Charge.objects.select_for_update().get(pk=attempt.charge_id)
                processing.saved_card_outcome(locked, "provider_error", card=card)
        except Exception:
            logger.exception(
                "Sense avís de l'error del proveïdor (%r), intent %s", error, attempt.pk
            )
        raise


def _still_applies(notice, provider, today) -> bool:
    """El motiu d'un avís encara hi és (per tornar a provar-ne els correus)."""
    if notice.case in (
        CARD_CLOSED,
        NOT_MEMBER,
        PENDING_MEMBER,
        PREFERENCE,
        PROVIDER,
        NOT_FEE,
        OTHER_PERSON,
        SAVED_CARD_OFF,
    ):
        return _unusable(notice.card, notice.charge, provider(), today) == notice.case
    if notice.case == TRANSFER_WAITING:
        return notice.charge.attempts.filter(status=S.IN_PROGRESS, method=TRANSFER).exists()
    return True  # la resta (també ARREARS i OPEN_FAILED): mentre la quota sigui pendent


def _not_charged(charge: Charge, card: SavedCard, case: str) -> None:
    """Una quota que aquesta targeta no pot cobrar, pel motiu `case`, sota el bloqueig del càrrec:
    els avisos una sola vegada per càrrec, targeta i motiu (`processing.saved_card_outcome`). La
    quota es continua provant cada dia (els arreus, no: surten de la llista un cop dits)."""
    with transaction.atomic():
        charge = Charge.objects.select_for_update().get(pk=charge.pk)
        processing.saved_card_outcome(charge, case, card=card)


def due_saved_card_charges(today):
    """Les quotes vençudes i pendents dels socis amb la targeta guardada, amb la targeta (P-302),
    menys els arreus ja dits. Què se'n fa ho decideix `charge_saved_card`, sota el bloqueig."""
    preferences = FeePaymentPreference.objects.filter(method=SAVED_CARD).select_related(
        "saved_card"
    )
    cards = {p.member_id: p.saved_card for p in preferences}
    due = (
        Charge.objects.filter(
            status=Charge.Status.PENDING,
            annual_fee__member_id__in=cards,
            annual_fee__due_on__lte=today,
        )
        .exclude(
            attempts__in=SavedCardAttempt.objects.filter(reached_provider=True).values("attempt")
        )
        .exclude(pk__in=SavedCardNotice.objects.filter(case=ARREARS).values("charge"))
        .select_related("annual_fee")
        .order_by("pk")
    )
    rows = [(c, cards[c.annual_fee.member_id]) for c in due]
    if rows:  # un cop per passada i sense cap càrrec bloquejat, per a `attempts.uncollectable`
        reconciliation.refresh()
    return rows


def send_saved_card_prenotices() -> int:
    """La tasca diària de l'avís previ (P-302, opció B): les quotes que es cobraran d'aquí a
    `PRENOTICE_DAYS` dies. Amb el cobrament automàtic apagat no avisa de res. Torna quants
    avisos ha posat a la cua."""
    if not settings.SAVED_CARD_AUTO_CHARGE_ENABLED or not charges_allowed():
        return 0
    today, provider = timezone.localdate(), functools.cache(get_provider)
    earliest = today + timedelta(days=business_settings.get(PRENOTICE_DAYS))
    queued = 0
    for charge, card in due_saved_card_charges(earliest):
        try:
            queued += _prenotify(charge, card, provider(), today, earliest)
        except Exception:
            logger.exception("No s'ha pogut avisar del cobrament del càrrec %s", charge.pk)
    return queued


def _prenotify(charge: Charge, card: SavedCard | None, provider, today, earliest) -> bool:
    """Un sol avís per cobrament, amb el càrrec bloquejat. No s'avisa del que aquell dia no es
    podria cobrar: ho diran, si cal, els avisos de `charge_due_saved_cards`. Si el correu falla o
    surt tard, l'endemà se n'envia un altre amb un dia nou, mentre hi càpiga a la finestra."""
    with transaction.atomic():
        charge = Charge.objects.select_for_update().get(pk=charge.pk)
        due_on = charge.annual_fee.due_on
        charge_on = max(due_on, earliest)
        waiting = Q(email__status__in=["queued", "deferred"], charge_on__gt=today)
        if (
            charge.status != Charge.Status.PENDING
            or charge_on > due_on + timedelta(days=business_settings.get(WINDOW))
            or _unusable(card, charge, provider, charge_on)
            or attempts.uncollectable([charge.pk])
            or _prenotices(charge, card).filter(_ANNOUNCED | waiting).exists()
        ):
            return False
        to = recipients.email_for(charge.person)
        if not to:
            return False
        context = {
            "concept": charge.concept,
            "amount": charges.euros(charge.amount_cents),
            "collection_date": charge_on,
            "last4": card.last4,
            "link": settings.PUBLIC_SITE_URL + reverse("payments:fee_method"),
        }
        email = mail.queue_email(PRENOTICE_TEMPLATE, to=to, person=charge.person, context=context)
        if email is None:
            return False
        SavedCardPreNotice.objects.create(
            charge=charge,
            card=card,
            amount_cents=charge.amount_cents,
            charge_on=charge_on,
            email=email,
        )
        details = {"charge_on": charge_on.isoformat(), "card": card.pk}
        audit.record(
            PRENOTICE_QUEUED,
            actor=audit.system(SAVED_CARD_ACTOR),
            target=charge,
            details=details,
        )
    return True


def charge_due_saved_cards() -> int:
    """La tasca diària: cobra cada quota de `due_saved_card_charges` i torna quantes ordres ha
    obert. Un error en un càrrec no atura els altres."""
    if not settings.SAVED_CARD_AUTO_CHARGE_ENABLED:
        return 0  # apagat per defecte: ni intents, ni avisos, ni registre
    if not charges_allowed():
        return 0  # nivell 1: res a cobrar, i res al registre cada dia
    today, provider = timezone.localdate(), functools.cache(get_provider)  # només si cal
    processing.retry_outcomes(lambda notice: _still_applies(notice, provider, today))
    started = 0
    for charge, card in due_saved_card_charges(today):
        try:
            try:
                charge_saved_card(charge, card, provider=provider(), today=today)
                started += 1
            except CardNotUsable as error:
                _not_charged(charge, card, error.case)
            except (attempts.ChargeNotPayable, attempts.AttemptInProgress):
                pass  # ja té un intent, ja no és pendent o encara no s'ha avisat
        except Exception:
            logger.exception("No s'ha pogut cobrar el càrrec %s amb la targeta guardada", charge.pk)
    return started
