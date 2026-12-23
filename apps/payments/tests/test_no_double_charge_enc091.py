"""ENC-091: cap cobrament automàtic no torna a cobrar una quota que potser ja s'ha pagat (P-392,
RN-M05b-31, RN-M05b-04), i una remesa anul·lada no deixa cap avís per enviar (L-M05b-04). Els
casos són de dues revisions independents (lots S i T, i lot U). Només dades inventades."""

import threading
from datetime import timedelta
from unittest import mock

import pytest
from django.core import mail as outbox
from django.db import connection
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.activities.tests.test_enrolment import _committed_manager
from apps.core import audit, imports, mail
from apps.core.models import AccountRole, Charge, LegalText, OutgoingEmail, Role
from apps.core.tests.conftest import make_admin  # noqa: F401
from apps.payments import attempts, checkout, remittances, returns, sepa_xml
from apps.payments.models import (
    DirectDebitItem,
    FeePaymentPreference,
    PaymentAttempt,
    SavedCardNotice,
    SavedCardPreNotice,
)
from apps.payments.providers import fake
from apps.payments.tests.test_preferences import card, prefer
from apps.payments.tests.test_remittance_settlement import club, sent, treasurer  # noqa: F401
from apps.payments.tests.test_remittances import (  # noqa: F401
    collection_date,
    iban,
    new_member,
    signer,
    text,
)
from apps.payments.tests.test_returns import collected  # noqa: F401
from apps.payments.tests.test_saved_card_charge import announce
from apps.treasury import reconciliation
from apps.treasury.models import StatementLineState
from apps.treasury.tests.test_reconciliation import ref
from apps.treasury.tests.test_views import client_for
from conftest import PASSWORD, CommittedDataTestCase

pytestmark = pytest.mark.django_db
S = PaymentAttempt.Status
SYSTEM = audit.system("proves")


@pytest.fixture
def fee(signer, text):  # noqa: F811
    return new_member(1, signer=signer, text=text)


@pytest.fixture
def card_fee(signer, settings):  # noqa: F811
    """Una quota vençuda d'un soci amb la targeta guardada i el cobrament automàtic encès."""
    settings.PUBLIC_SITE_URL = "https://socis.example.org"
    settings.SAVED_CARD_AUTO_CHARGE_ENABLED = True
    fake.reset()
    fee = new_member(1, mandate=False)
    saved = card(fee.member, expiry_month=8, expiry_year=2040)
    prefer(fee.member, signer, "saved_card", saved_card=saved)
    return fee, saved


def to_review(charge):
    """El banc no confirma la targeta: potser l'ha cobrada."""
    attempt = attempts.create_attempt(charge, "card")
    attempts.transition(attempt, S.IN_PROGRESS, by=SYSTEM)
    return attempts.transition(attempt, S.TO_REVIEW, by=SYSTEM, reason="Sense confirmació")


def bank_line(amount, concept, by, day=None, sha="2"):
    """Una línia d'un extracte acabat d'importar."""
    batch = imports.open_confirmed(
        "bank_statement", file_sha256=sha * 64, by=by, counts={"new_count": 1}
    )
    row = {
        "row": 2, "result": "new", "value_date": day or timezone.localdate(),
        "amount_cents": amount, "concept": concept, "balance_cents": None,
    }  # fmt: skip
    imports.add_lines(batch, [row])
    reconciliation.refresh()
    return imports.statement_lines(batch).get()


def proposed_transfer(charge, by, day=None):
    """La transferència del soci ja és a l'extracte, amb la referència i sense confirmar."""
    line = bank_line(charge.amount_cents, f"TRANSF {ref(charge)} QUOTA", by, day)
    assert StatementLineState.objects.get(statement_line=line).status == "proposed"
    return line


def build(by):
    return remittances.build_remittance("2026-12", collection_date(), by)


def test_a_payment_to_review_stays_out_of_the_remittance_until_it_is_decided(
    fee,
    treasurer,  # noqa: F811
):
    attempt = to_review(fee.charge)
    assert remittances.preview(collection_date()).excluded == [(fee, attempts.UNDER_REVIEW)]
    with pytest.raises(remittances.EmptyRemittance):
        build(treasurer)

    attempts.transition(attempt, S.FAILED, by=treasurer, reason="El banc no l'ha cobrat")
    assert build(treasurer).item_count == 1


def test_a_proposed_transfer_stays_out_of_the_remittance(fee, treasurer):  # noqa: F811
    line = proposed_transfer(fee.charge, treasurer)
    assert remittances.preview(collection_date()).excluded == [(fee, attempts.TRANSFER_PROPOSED)]
    with pytest.raises(remittances.EmptyRemittance):
        build(treasurer)

    reconciliation.exclude(line, reason="És d'una altra cosa", by=treasurer)
    assert build(treasurer).item_count == 1


@pytest.mark.parametrize("paid_by", ["targeta a revisar", "transferència proposada"])
def test_the_saved_card_neither_announces_nor_charges_it(
    card_fee,
    treasurer,  # noqa: F811
    paid_by,
):
    fee, saved = card_fee
    if paid_by == "targeta a revisar":
        to_review(fee.charge)
    else:
        proposed_transfer(fee.charge, treasurer)
    before = PaymentAttempt.objects.count()

    assert checkout.send_saved_card_prenotices() == 0 == SavedCardPreNotice.objects.count()
    announce(fee.charge, saved)
    assert checkout.charge_due_saved_cards() == 0
    assert PaymentAttempt.objects.count() == before and not fake._orders
    assert not SavedCardNotice.objects.exists()


@pytest.fixture
def transferred_before_the_retry(collected, treasurer):  # noqa: F811
    """El rebut torna, el soci paga per transferència i l'extracte s'importa abans que el tresorer
    decideixi el reintent: amb el càrrec «retornat», la línia es va desar sense proposta."""
    item = collected[0]
    returns.register_return(item, "AM04", by=treasurer)
    charge = Charge.objects.get(pk=item.attempt.charge_id)
    line = bank_line(charge.amount_cents, f"TRANSF {ref(charge)} QUOTA", treasurer)
    returns.confirm(item, returns.RETRY, by=treasurer)
    assert StatementLineState.objects.get(statement_line=line).status == "pending"
    return charge.annual_fee


def test_a_returned_fee_already_transferred_is_not_in_the_next_remittance(
    transferred_before_the_retry,
    treasurer,  # noqa: F811
):
    with pytest.raises(remittances.EmptyRemittance):
        build(treasurer)


def test_a_fee_reopened_while_the_remittance_is_built_waits_for_the_next_one(
    collected,  # noqa: F811
    treasurer,  # noqa: F811
):
    """Ningú no ha mirat encara si l'extracte ja la porta pagada."""
    item = collected[0]
    returns.register_return(item, "AM04", by=treasurer)
    refresh = reconciliation.refresh

    def meanwhile():
        refresh()
        returns.confirm(item, returns.RETRY, by=treasurer)

    with (
        mock.patch.object(reconciliation, "refresh", meanwhile),
        pytest.raises(remittances.EmptyRemittance),
    ):
        build(treasurer)


def test_the_preview_screen_says_so_before_building_it(
    transferred_before_the_retry,
    treasurer,  # noqa: F811
):
    response = client_for(treasurer).post(
        reverse("administration:payments_remittances"),
        {"period": "2026-12", "collection_date": collection_date().isoformat()},
    )
    excluded = [(transferred_before_the_retry, attempts.TRANSFER_PROPOSED)]
    assert response.context["preview"].excluded == excluded
    assert str(attempts.TRANSFER_PROPOSED) in response.content.decode()


def test_the_saved_card_does_not_charge_a_returned_fee_already_transferred(
    transferred_before_the_retry,
    settings,
):
    settings.PUBLIC_SITE_URL = "https://socis.example.org"
    settings.SAVED_CARD_AUTO_CHARGE_ENABLED = True
    fake.reset()
    fee = transferred_before_the_retry
    saved = card(fee.member, expiry_month=8, expiry_year=2040)
    FeePaymentPreference.objects.filter(member=fee.member).update(
        method="saved_card", mandate=None, saved_card=saved
    )
    before = PaymentAttempt.objects.count()

    assert checkout.send_saved_card_prenotices() == 0 == SavedCardPreNotice.objects.count()
    StatementLineState.objects.update(status="pending")  # cada tasca ho mira pel seu compte
    announce(fee.charge, saved)
    assert checkout.charge_due_saved_cards() == 0
    assert PaymentAttempt.objects.count() == before and not fake._orders
    assert not SavedCardNotice.objects.exists()


@pytest.mark.parametrize("task", ["send_saved_card_prenotices", "charge_due_saved_cards"])
def test_the_statement_is_read_once_however_many_fees(card_fee, signer, task):  # noqa: F811
    """Una sola vegada per passada, i cap si no hi ha cap quota per mirar."""
    other = new_member(2, mandate=False)
    saved = card(other.member, provider_card_id="c-2", expiry_month=8, expiry_year=2040)
    prefer(other.member, signer, "saved_card", saved_card=saved)
    with mock.patch.object(reconciliation, "refresh", wraps=reconciliation.refresh) as refresh:
        getattr(checkout, task)()
        assert refresh.call_count == 1
        Charge.objects.update(status=Charge.Status.PAID)
        getattr(checkout, task)()
        assert refresh.call_count == 1


def test_no_email_says_the_card_failed_while_the_bank_is_collecting(
    fee,
    treasurer,  # noqa: F811
    settings,
):
    """El soci ha passat a la targeta amb la quota ja a la remesa, i la finestra s'ha acabat."""
    settings.PUBLIC_SITE_URL = "https://socis.example.org"
    settings.SAVED_CARD_AUTO_CHARGE_ENABLED = True
    build(treasurer)
    saved = card(fee.member, expiry_month=8, expiry_year=2040)
    FeePaymentPreference.objects.filter(member=fee.member).update(
        method="saved_card", mandate=None, saved_card=saved
    )
    emails = OutgoingEmail.objects.count()
    later = timezone.localdate() + timedelta(days=8)
    assert later < collection_date()
    with mock.patch.object(checkout.timezone, "localdate", lambda *a: later):
        checkout.charge_due_saved_cards()
    assert PaymentAttempt.objects.get().status == S.SENT_TO_BANK
    assert OutgoingEmail.objects.count() == emails and not SavedCardNotice.objects.exists()


def test_a_remittance_of_one_receipt_and_a_transfer_of_the_same_amount(
    fee,
    treasurer,  # noqa: F811
):
    """El banc rebutja la remesa i el soci paga per transferència: abans, cap de les dues coses no
    es podia tancar."""
    remittance = build(treasurer)
    sepa_xml.remittance_file(remittance, treasurer)
    remittances.mark_remittance_sent(remittance, file_deleted=True, by=treasurer)
    line = proposed_transfer(fee.charge, treasurer, day=collection_date())
    with pytest.raises(reconciliation.ReconciliationRejected, match="és en una remesa"):
        reconciliation.confirm(line, by=treasurer)

    remittances.cancel_remittance(
        remittance, reason="Rebutjada pel banc", not_collected=True, by=treasurer
    )
    reconciliation.confirm(line, by=treasurer)
    fee.charge.refresh_from_db()
    assert fee.charge.status == Charge.Status.PAID


@pytest.mark.parametrize("status", ["queued", "deferred"])
def test_the_notice_of_a_cancelled_remittance_is_not_sent(fee, treasurer, status):  # noqa: F811
    remittance = build(treasurer)
    email = DirectDebitItem.objects.get().prenotice_email
    OutgoingEmail.objects.filter(pk=email.pk).update(status=status)
    remittances.cancel_remittance(remittance, reason="Creada per error", by=treasurer)
    mail.release_deferred()
    mail.deliver(email.pk)
    email.refresh_from_db()
    assert (email.status, email.last_error) == ("failed", "Remesa anul·lada")
    assert not outbox.outbox and DirectDebitItem.objects.get().prenotified_at is None


def test_a_notice_already_sent_stays_as_it_was(fee, treasurer):  # noqa: F811
    remittance = build(treasurer)
    email = DirectDebitItem.objects.get().prenotice_email
    mail.deliver(email.pk)
    remittances.cancel_remittance(remittance, reason="Creada per error", by=treasurer)
    email.refresh_from_db()
    assert email.status == "sent" and DirectDebitItem.objects.get().prenotified_at


class TestAtTheSameTime(CommittedDataTestCase):
    def setUp(self):
        overridden = override_settings(
            SEPA_CREDITOR_IDENTIFIER="ES00ZZZ00000000", CLUB_IBAN_TRANSFERENCIES=iban(999)
        )
        overridden.enable()
        self.addCleanup(overridden.disable)
        self.by = by = _committed_manager()
        AccountRole.objects.create(admin_account=by, role=Role.objects.get(code="treasurer"))
        legal = LegalText.objects.create(kind="sepa_mandate", version=1, content="Prova.")
        account = Account.objects.create_personal(by.person, "s@example.org", PASSWORD)
        self.fee = new_member(1, signer=account, text=legal)

    def meanwhile(self, name, call, other):
        """Executa `call` i, just abans del seu primer pas `name` de la conciliació, `other` en
        una altra connexió, que s'ha d'esperar. Torna el resultat (o l'error) de tots dos."""
        real, results = getattr(reconciliation, name), {}

        def run(key, function):
            try:
                results[key] = function()
            except Exception as error:
                results[key] = type(error)

        def in_another_connection():
            run("other", other)
            connection.close()

        thread = threading.Thread(target=in_another_connection)

        def step(*args, **kwargs):
            if not thread.ident:
                thread.start()
                thread.join(2)
                assert thread.is_alive(), results
            return real(*args, **kwargs)

        with mock.patch.object(reconciliation, name, step):
            run("call", call)
        thread.join(30)
        self.fee.charge.refresh_from_db()
        return results["call"], results["other"]

    def test_confirming_a_transfer_while_the_remittance_is_built(self):
        """Els càrrecs es bloquegen abans de mirar si són en una remesa: la que es crea alhora
        s'espera i, quan pot seguir, la quota ja és pagada."""
        line = proposed_transfer(self.fee.charge, self.by)
        _done, result = self.meanwhile(
            "_reconcile",
            lambda: reconciliation.confirm(line, by=self.by),
            lambda: build(self.by),
        )
        assert self.fee.charge.status == Charge.Status.PAID
        assert result is remittances.EmptyRemittance
        assert not PaymentAttempt.objects.filter(method="direct_debit").exists()

    def test_matching_by_hand_while_the_remittance_is_settled(self):
        """Qui casa l'abonament té els càrrecs i espera el pany de la conciliació: casar-ne un a mà
        es rebutja abans de bloquejar-lo, i no s'esperen l'un a l'altre."""
        remittance = build(self.by)
        sepa_xml.remittance_file(remittance, self.by)
        remittances.mark_remittance_sent(remittance, file_deleted=True, by=self.by)
        cents = remittance.total_cents
        transfer = bank_line(cents, "TRANSF SENSE REF", self.by)
        credit = bank_line(cents, "ABONO", self.by, sha="3")
        rejected, settled = self.meanwhile(
            "_matchable",
            lambda: reconciliation.match(
                transfer, [self.fee.charge_id], reason="Prova inventada", by=self.by
            ),
            lambda: remittances.settle_remittance(remittance, credit, by=self.by),
        )
        assert rejected is reconciliation.ReconciliationRejected
        assert settled.status == "settled" and self.fee.charge.status == Charge.Status.PAID
