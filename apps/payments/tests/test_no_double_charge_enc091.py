"""ENC-091: cap cobrament automàtic no torna a cobrar una quota que potser ja s'ha pagat (P-392,
RN-M05b-31, RN-M05b-04), i una remesa anul·lada no deixa cap avís per enviar (L-M05b-04). Els sis
casos són d'una revisió independent dels lots S i T. Només dades inventades."""

import threading
from datetime import timedelta
from unittest import mock

import pytest
from django.core import mail as outbox
from django.db import connection
from django.test import override_settings
from django.utils import timezone

from apps.accounts.models import Account
from apps.activities.tests.test_enrolment import _committed_manager
from apps.core import audit, imports, mail
from apps.core.models import AccountRole, Charge, LegalText, OutgoingEmail, Role
from apps.core.tests.conftest import make_admin  # noqa: F401
from apps.payments import attempts, checkout, remittances, sepa_xml
from apps.payments.models import (
    DirectDebitItem,
    FeePaymentPreference,
    PaymentAttempt,
    SavedCardNotice,
    SavedCardPreNotice,
)
from apps.payments.providers import fake
from apps.payments.tests.test_preferences import card, prefer
from apps.payments.tests.test_remittance_settlement import club, treasurer  # noqa: F401
from apps.payments.tests.test_remittances import (  # noqa: F401
    collection_date,
    iban,
    new_member,
    signer,
    text,
)
from apps.payments.tests.test_saved_card_charge import announce
from apps.treasury import reconciliation
from apps.treasury.models import StatementLineState
from apps.treasury.tests.test_reconciliation import ref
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


def proposed_transfer(charge, by, day=None):
    """La transferència del soci ja és a l'extracte, amb la referència i sense confirmar."""
    batch = imports.open_confirmed(
        "bank_statement", file_sha256="2" * 64, by=by, counts={"new_count": 1}
    )
    row = {
        "row": 2, "result": "new", "value_date": day or timezone.localdate(),
        "amount_cents": charge.amount_cents, "concept": f"TRANSF {ref(charge)} QUOTA",
        "balance_cents": None,
    }  # fmt: skip
    imports.add_lines(batch, [row])
    line = imports.statement_lines(batch).get()
    reconciliation.refresh()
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
    def test_confirming_a_transfer_while_the_remittance_is_built(self):
        """Els càrrecs es bloquegen abans de mirar si són en una remesa: la que es crea alhora
        s'espera i, quan pot seguir, la quota ja és pagada."""
        with override_settings(
            SEPA_CREDITOR_IDENTIFIER="ES00ZZZ00000000", CLUB_IBAN_TRANSFERENCIES=iban(999)
        ):
            by = _committed_manager()
            AccountRole.objects.create(admin_account=by, role=Role.objects.get(code="treasurer"))
            legal = LegalText.objects.create(kind="sepa_mandate", version=1, content="Prova.")
            account = Account.objects.create_personal(by.person, "s@example.org", PASSWORD)
            fee = new_member(1, signer=account, text=legal)
            line = proposed_transfer(fee.charge, by)
            StatementLineState.objects.update(status="pending")  # la remesa no la veu encara
            real, result = reconciliation._reconcile, []

            def other():
                try:
                    result.append(build(by))
                except Exception as error:
                    result.append(type(error))
                finally:
                    connection.close()

            thread = threading.Thread(target=other)

            def meanwhile(*args, **kwargs):
                thread.start()
                thread.join(2)
                assert thread.is_alive(), result
                return real(*args, **kwargs)

            with mock.patch.object(reconciliation, "_reconcile", meanwhile):
                reconciliation.confirm(line, by=by)
            thread.join(30)
        fee.charge.refresh_from_db()
        assert fee.charge.status == Charge.Status.PAID
        assert result == [remittances.EmptyRemittance]
        assert not PaymentAttempt.objects.filter(method="direct_debit").exists()
