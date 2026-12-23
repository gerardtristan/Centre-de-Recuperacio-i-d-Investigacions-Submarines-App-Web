"""ENC-082 (L-M05b-07, RN-M05b-22, RN-M01-20): una quota que és en una remesa no s'anul·la mentre
és al banc. La baixa tira endavant i la quota espera: cobrada, el pagament surt a «Pagaments per
revisar» (RN-M01-89); si la remesa s'anul·la o el banc la torna, segueix la RN-M01-20. Només dades
inventades."""

import datetime
import html
import threading
import time
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse

from apps.accounts.models import Account
from apps.core import audit, charges
from apps.core.models import AuditEntry, Charge, LegalText, OutgoingEmail, Payment, Person, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members import fees, services
from apps.members.models import AnnualFee, Member
from apps.members.tests.test_cards import make_member
from apps.payments import bank_returns, remittances, returns
from apps.payments.models import DirectDebitRemittance, PaymentAttempt
from apps.payments.tests.test_bank_returns import CONFIRM_URL, pain002, tx
from apps.payments.tests.test_leave_revokes_enc061 import leave, secretary  # noqa: F401 (fixture)
from apps.payments.tests.test_mandate_revoked_after_remittance import (  # noqa: F401 (fixtures)
    club,
    send,
    treasurer,
)
from apps.payments.tests.test_remittance_settlement import bank_line
from apps.payments.tests.test_remittances import (  # noqa: F401 (fixtures)
    collection_date,
    iban,
    new_fee,
    new_member,
    signer,
    text,
)
from apps.payments.tests.test_returns import settle
from apps.treasury.tests.test_views import client_for
from conftest import PASSWORD, CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db
R = Role.Code
S = Charge.Status


@pytest.fixture
def sent(signer, text, treasurer):  # noqa: F811
    """Una remesa enviada amb dues quotes que vencen d'aquí a uns dies, i els seus dos socis."""
    due = services.local_today() + datetime.timedelta(days=5)
    with mock.patch("apps.payments.tests.test_remittances.due_today", return_value=due):
        new_member(1, signer=signer, text=text)
        new_member(2, signer=signer, text=text)
    return send(remittances.build_remittance("2026-12", collection_date(), treasurer), treasurer)


def fee_of(n):
    return AnnualFee.objects.select_related("charge", "member").get(member__member_number=n)


def test_l_m05b_07_the_leave_goes_on_and_the_remittance_can_be_settled(
    sent,
    treasurer,  # noqa: F811
    secretary,  # noqa: F811
):
    leave(fee_of(1).member, secretary)
    fee = fee_of(1)
    assert fee.member.status == Member.Status.LEFT
    assert fee.charge.status == S.PENDING  # el banc el cobrarà igualment

    settle(sent, treasurer)

    assert DirectDebitRemittance.objects.get().status == "settled"
    assert fee_of(1).charge.status == fee_of(2).charge.status == S.PAID
    # RN-M01-89: cap devolució sola; el tresorer hi decideix.
    assert fees.payments_to_review() == [fee]
    assert fee_of(1).member.status == Member.Status.LEFT


def test_rn_m01_20_the_fee_is_annulled_when_the_remittance_is(
    sent,
    treasurer,  # noqa: F811
    secretary,  # noqa: F811
):
    member = fee_of(1).member
    old = new_fee(member, period=2025)  # venç avui: es continua devent
    leave(member, secretary)

    remittances.cancel_remittance(
        sent, reason="El banc l'ha rebutjada", not_collected=True, by=treasurer
    )

    states = dict(AnnualFee.objects.values_list("pk", "charge__status"))
    kept = fee_of(2).pk
    (annulled,) = set(states) - {old.pk, kept}
    assert states == {annulled: S.CANCELLED, old.pk: S.PENDING, kept: S.PENDING}
    charge = AnnualFee.objects.get(pk=annulled).charge
    assert "Baixa amb data efectiva" in charge.cancel_reason


def test_rn_m01_20_a_returned_receipt_does_not_ask_who_left_to_pay(
    sent,
    treasurer,  # noqa: F811
    secretary,  # noqa: F811
):
    leave(fee_of(1).member, secretary)
    settle(sent, treasurer)
    item = sent.items.get(attempt__charge=fee_of(1).charge)

    assert returns.register_return(item, "MS02", by=treasurer) == returns.ANNULLED

    assert fee_of(1).charge.status == S.CANCELLED
    assert not OutgoingEmail.objects.filter(template=returns.ALTERNATIVE_TEMPLATE).exists()
    # Qui continua sent soci rep l'alternativa, com sempre.
    other = sent.items.get(attempt__charge=fee_of(2).charge)
    assert returns.register_return(other, "MS02", by=treasurer) == returns.ALTERNATIVE


def test_the_leave_does_not_wait_for_a_returned_fee(
    sent,
    treasurer,  # noqa: F811
    secretary,  # noqa: F811
):
    """Amb una quota retornada per decidir, la baixa es rebutjava."""
    settle(sent, treasurer)
    item = sent.items.get(attempt__charge=fee_of(1).charge)
    assert returns.register_return(item, "MS02", by=treasurer) == returns.ALTERNATIVE

    leave(fee_of(1).member, secretary)

    assert fee_of(1).member.status == Member.Status.LEFT
    assert fee_of(1).charge.status == S.RETURNED
    url = reverse("administration:payments_return_decision", args=[item.pk])
    page = client_for(treasurer).post(url, {"decision": returns.ALTERNATIVE}, follow=True)
    assert "ja és de baixa" in main_of(page.content.decode())
    assert fee_of(1).charge.status == S.CANCELLED
    assert not OutgoingEmail.objects.filter(template=returns.ALTERNATIVE_TEMPLATE).exists()


def test_enc_090_the_bank_file_says_what_happened_to_who_left(
    sent,
    treasurer,  # noqa: F811
    secretary,  # noqa: F811
):
    """El missatge deia que s'havia aplicat l'alternativa de pagament també a qui ja és baixa."""
    leave(fee_of(1).member, secretary)
    settle(sent, treasurer)
    item = sent.items.get(attempt__charge=fee_of(1).charge)
    preview = bank_returns.preview(pain002(tx(item.end_to_end_id, "MS02")), by=treasurer)

    page = client_for(treasurer).post(CONFIRM_URL, {"testimoni": preview["token"]}, follow=True)

    assert "si el soci ja és de baixa i no la deu, la quota queda anul·lada" in html.unescape(
        main_of(page.content.decode())
    )
    assert fee_of(1).charge.status == S.CANCELLED


def test_enc_090_a_returned_fee_can_be_annulled_once_the_return_is_decided(
    sent,
    treasurer,  # noqa: F811
):
    settle(sent, treasurer)
    item = sent.items.get(attempt__charge=fee_of(1).charge)
    returns.register_return(item, "AM04", by=treasurer)
    with pytest.raises(ValidationError, match="decideix el retorn"):
        fees.cancel_fee(fee_of(1), by=treasurer, reason="Prova")
    returns.confirm(item, returns.RETRY, by=treasurer)
    fees.cancel_fee(fee_of(1), by=treasurer, reason="Prova")
    assert fee_of(1).charge.status == S.CANCELLED


@pytest.mark.parametrize("action", ["cancel", "exempt"])
def test_rn_m05b_22_it_cannot_be_annulled_or_exempted(sent, make_admin, action):  # noqa: F811
    by = make_admin(R.PRESIDENT)
    with mock.patch.object(fees, "_require_exempt_permission"):  # es prova la guarda, no P22
        act = {"cancel": fees.cancel_fee, "exempt": fees.exempt_fee}[action]
        with pytest.raises(ValidationError, match="remesa"):
            act(fee_of(1), by=by, reason="Prova")
    assert fee_of(1).charge.status == S.PENDING
    assert set(PaymentAttempt.objects.values_list("status", flat=True)) == {"sent_to_bank"}


def test_a_charge_that_cannot_be_paid_is_a_message_and_not_an_error(sent, treasurer):  # noqa: F811
    """Una remesa que ja portava un càrrec anul·lat donava un error 500 en casar-la."""
    charge = fee_of(1).charge
    with mock.patch.object(charges, "_CANCEL_GUARDS", []):
        charges.cancel(charge, "Prova", by=audit.system("proves"))
    line = bank_line(18000, treasurer)
    url = reverse("administration:payments_remittance_settle", args=[sent.pk])

    page = client_for(treasurer).post(
        url, {"line": line.pk, "fee": "0", "confirm": "1"}, follow=True
    )

    assert page.status_code == 200 and "no ha canviat res" in main_of(page.content.decode())
    assert DirectDebitRemittance.objects.get().status == "sent_to_bank"
    assert not Payment.objects.exists()


def test_l_m05b_10_the_empty_list_says_how_many_members_pay_by_direct_debit(
    signer,  # noqa: F811
    text,  # noqa: F811
    treasurer,  # noqa: F811
):
    url = reverse("administration:payments_remittances")
    client = client_for(treasurer)
    assert "0 socis amb la domiciliació activa" in main_of(client.get(url).content.decode())
    new_member(1, signer=signer, text=text)
    new_member(2, signer=signer, text=text, debit=False)
    new_member(3, mandate=False)
    html = main_of(client.get(url).content.decode())
    assert "Encara no has generat cap remesa." in html
    assert "1 soci amb la domiciliació activa" in html


class TestSimultaneous(CommittedDataTestCase):
    """Anul·lar la quota i crear la remesa alhora: la remesa no neix amb un càrrec anul·lat."""

    def test_the_remittance_waits_for_the_annulment(self):
        allowed = mock.patch.object(remittances, "has_perm", return_value=True)
        allowed.start()
        self.addCleanup(allowed.stop)
        legal = LegalText.objects.create(kind="sepa_mandate", version=1, content="Prova.")
        holder = make_member(first="Signant", number=9999, document="99999999R")
        account = Account.objects.create_personal(holder.person, "signant@example.org", PASSWORD)
        first = new_member(1, signer=account, text=legal)
        second = new_member(2, signer=account, text=legal)
        person = Person.objects.create(first_name="Tresorer", origin="in_person")
        by = Account.objects.create_admin(person, "tresoreria.simultania")
        annulling = threading.Event()

        def annul():
            with transaction.atomic():
                charges.cancel(first.charge, "Prova", by=audit.system("proves"))
                annulling.set()
                time.sleep(1)

        def build():
            annulling.wait(20)
            return remittances.build_remittance("2026-12", collection_date(), by).pk

        run_together([annul, build])

        (attempt,) = PaymentAttempt.objects.all()
        assert attempt.charge_id == second.charge_id
        remittance = DirectDebitRemittance.objects.get()
        assert (remittance.item_count, remittance.total_cents) == (1, 9000)


def test_the_guard_is_only_for_what_is_at_the_bank(sent, treasurer):  # noqa: F811
    charge = new_member(3, mandate=False).charge
    charges.cancel(charge, "Prova", by=audit.system("proves"))
    assert charge.status == S.CANCELLED
    with pytest.raises(charges.CancelNotAllowed):
        charges.cancel(fee_of(1).charge, "Prova", by=audit.system("proves"))
    assert not AuditEntry.objects.filter(
        action="charges.status_changed", target_id=str(fee_of(1).charge_id)
    ).exists()
