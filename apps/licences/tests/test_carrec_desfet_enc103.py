# ruff: noqa: F811
"""ENC-103 (P-1258 A i P-1242 A, decisió 132): el mateix que `activities/test_carrec_desfet_enc103`
per a una llicència cancel·lada o no tramitada a temps. Només dades inventades."""

import pytest

from apps.accounts.models import Account
from apps.core import charges, events
from apps.core.models import AuditEntry, Charge, Event, Notice, OutgoingEmail
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences.models import Licence, LicenceRefundProposal, ValidityRule
from apps.licences.services import cancel, decide_refund
from apps.payments import attempts, checkout, refunds
from apps.payments.models import PaymentAttempt
from apps.treasury import reconciliation
from apps.treasury.tests.test_reconciliation import lines, ref

from .test_cancel import requested, secretary, treasurer  # noqa: F401 (fixtures)
from .test_request import options, priced, soci  # noqa: F401 (fixtures)

P = LicenceRefundProposal.Status


def match(charge, by):
    (line,) = lines(by, (charge.amount_cents, f"TRANSF {ref(charge)}"))
    done = reconciliation.confirm(line, by=by)
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=charge.pk):
        events.deliver(event.pk)
    return done


@pytest.fixture
def undone(requested, secretary, treasurer):
    treasurer.notification_email = "tresoreria@example.org"
    treasurer.save()
    done = match(requested.charge, treasurer)
    cancel(requested, "Es dona de baixa", actor=secretary)
    reconciliation.undo(done, reason="Casada per error.", by=treasurer)
    requested.refresh_from_db()
    return requested


def test_nobody_can_pay_a_cancelled_licence(undone):
    charge = Charge.objects.get(pk=undone.charge_id)
    account = Account.objects.get(person=charge.person, kind=Account.Kind.PERSONAL)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    account.refresh_from_db()
    assert charge.status == Charge.Status.PENDING
    with pytest.raises(attempts.ChargeNotPayable) as error:
        checkout.start_payment(charge, PaymentAttempt.Method.CARD, account)
    assert type(error.value) is attempts.ChargeNotPayable
    assert list(refunds.charges_to_void()) == [charge]


@pytest.mark.parametrize(
    "changes", [{}, {"status": Licence.Status.LAPSED, "validity_rule": ValidityRule.SINGLE_DAY}]
)
def test_matched_again_there_is_a_new_proposal_and_one_refund(undone, treasurer, changes):
    if changes:  # «No tramitada a temps»: només les d'un dia (RN-M06-20)
        Licence.objects.filter(pk=undone.pk).update(**changes)
    decide_refund(undone.refund_proposal, approve=False, note="Desfet.", actor=treasurer)

    match(undone.charge, treasurer)
    proposal = LicenceRefundProposal.objects.get()
    assert (proposal.status, proposal.amount_cents) == (P.PROPOSED, undone.charge.amount_cents)
    assert AuditEntry.objects.filter(action=refunds.PROPOSED_AGAIN).count() == 1
    assert OutgoingEmail.objects.filter(template="avis-devolucio-llicencia").count() == 2

    decide_refund(proposal, approve=True, note="Cancel·lada.", actor=treasurer)
    undone.charge.refresh_from_db()
    assert undone.charge.status == Charge.Status.CANCELLED


def test_undoing_a_transfer_tells_who_files_the_licence(requested, secretary, treasurer):
    done = match(requested.charge, treasurer)
    Notice.objects.all().delete()
    reconciliation.undo(done, reason="Casada per error.", by=treasurer)
    [notice] = Notice.objects.filter(account=secretary)
    assert notice.title == "El pagament s'ha anul·lat i el càrrec torna a estar pendent"
    assert notice.text.startswith(f"Llicència {requested.pk} (")
    requested.refresh_from_db()
    assert requested.status == Licence.Status.PAID and not charges.unpayable([requested.charge_id])
