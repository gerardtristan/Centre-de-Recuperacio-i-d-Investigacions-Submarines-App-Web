"""ENC-099: la proposta de devolució d'una llicència és del que queda per tornar (CA-M06-13), i un
pagament desfet després s'explica en comptes de donar un error. Només dades inventades."""

import html
from uuid import uuid4

import pytest

from apps.core import charges
from apps.core.models import Charge, Payment
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences.models import LicenceRefundProposal
from apps.licences.services import cancel, decide_refund
from apps.licences.tests.test_cancel import (  # noqa: F401 (fixtures)
    paid,
    requested,
    secretary,
    treasurer,
)
from apps.licences.tests.test_request import options, priced, soci  # noqa: F401 (fixtures)
from apps.payments import refunds
from apps.payments.models import RefundRequest
from apps.payments.providers.base import ProviderError
from apps.payments.providers.fake import FakeProvider
from apps.payments.tests.test_refund_screens import decision_url, fresh_code
from apps.treasury.tests.test_views import client_for


def give_back(charge, amount, by):
    (payment,) = charges.active_payments(charge)
    return refunds.refund(payment, amount, reason="Bona voluntat.", key=uuid4(), by=by)


def test_a_part_already_given_back_is_left_out_of_the_proposal(paid, secretary, treasurer):  # noqa: F811
    give_back(paid.charge, 2000, treasurer)
    cancel(paid, "Es dona de baixa", actor=secretary)
    proposal = paid.refund_proposal
    assert proposal.amount_cents == 7000
    decide_refund(proposal, approve=True, note="La resta", actor=treasurer)
    amounts = RefundRequest.objects.values_list("amount_cents", flat=True)
    assert sorted(amounts) == [2000, 7000]


def test_a_refund_discarded_after_cancelling_hides_nothing(paid, secretary, treasurer):  # noqa: F811
    (payment,) = charges.active_payments(paid.charge)
    stuck = RefundRequest.objects.create(  # tot l'import, encara pendent al proveïdor
        payment=payment, amount_cents=9000, reason="Ja demanada.", key=uuid4(),
        channel=RefundRequest.Channel.PROVIDER, requested_by=treasurer,
    )  # fmt: skip
    cancel(paid, "Es dona de baixa", actor=secretary)
    refunds.discard(stuck, reason="El proveïdor no l'ha feta.", by=treasurer)
    proposal = LicenceRefundProposal.objects.get()
    assert (proposal.amount_cents, proposal.status) == (9000, "proposed")
    decide_refund(proposal, approve=True, note="Ara sí", actor=treasurer)
    paid.charge.refresh_from_db()
    assert paid.charge.status == Charge.Status.CANCELLED


def test_a_proposal_whose_refund_was_discarded_can_still_be_done(  # noqa: F811
    paid,  # noqa: F811
    secretary,  # noqa: F811
    treasurer,  # noqa: F811
    monkeypatch,
):
    cancel(paid, "Es dona de baixa", actor=secretary)
    proposal = paid.refund_proposal

    def down(*args):
        raise ProviderError("caigut (inventat)")

    with monkeypatch.context() as patch:
        patch.setattr(FakeProvider, "refund", down)
        with pytest.raises(ProviderError):
            decide_refund(proposal, approve=True, note="Vent", actor=treasurer)
    refunds.discard(RefundRequest.objects.get(), reason="No feta.", by=treasurer)
    assert decide_refund(proposal, approve=True, note="Vent", actor=treasurer).status == "done"


def test_a_payment_undone_after_cancelling_is_explained(requested, secretary, treasurer):  # noqa: F811
    charges.record_payment(
        requested.charge, method=Payment.Method.TRANSFER, origin="reconciliation", by=treasurer
    )
    cancel(requested, "Es dona de baixa", actor=secretary)
    requested.charge.refresh_from_db()
    charges.revert_paid_transfer(requested.charge, "Casada per error.", by=treasurer)
    client, address = client_for(treasurer), decision_url("llicencia", requested.refund_proposal)

    page = client.post(address, {"accio": "fes", "reason": "Vent.", "code": fresh_code(client)})
    assert page.status_code == 200
    assert "no hi ha res per tornar" in main_of(html.unescape(page.content.decode()))
    assert not RefundRequest.objects.exists()

    client.post(address, {"accio": "descarta", "reason": "Pagament desfet."})
    assert LicenceRefundProposal.objects.get().status == LicenceRefundProposal.Status.REJECTED
