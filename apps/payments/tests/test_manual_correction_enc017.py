"""Corregir un pagament registrat a mà per error (ENC-017; P-333 A, oberta, darrere de
l'interruptor apagat). Criteris: (1) només M14, amb motiu obligatori; (2) res no s'edita ni
s'esborra: anul·lacions i contramoviments; (3) tot o res; (4) registre amb qui, el motiu i el
valor anterior; (5) tornar a enviar el formulari no fa una segona correcció; (6) un pagament que
no és a mà no té l'acció, tampoc al servidor. Només dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.core.models import AuditEntry, Charge, Payment, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.models import Member
from apps.members.tests.test_roster import admin_client
from apps.payments import manual_corrections
from apps.payments.models import PaymentAttempt, ReceiptCancellation, RefundRequest
from apps.treasury import services
from apps.treasury.models import Movement
from apps.treasury.tests.test_manual_payment import cash, fee, record, treasurer  # noqa: F401

pytestmark = pytest.mark.django_db

REASON = "Registrat al càrrec equivocat (motiu inventat)"
URL = "administration:payments_manual_revert"
LIST = "administration:payments_list"
LINK = "Anul·la el pagament a mà"


@pytest.fixture
def switch_on():
    Setting.objects.filter(key=manual_corrections.SWITCH).update(initial_value=True)


@pytest.fixture
def paid(fee, treasurer, cash):  # noqa: F811
    record(fee, treasurer, cash)
    return Payment.objects.get(charge=fee.charge_id)


def revert(payment, by, reason=REASON):
    return manual_corrections.revert(payment, reason=reason, by=by)


def test_the_switch_starts_off_and_then_nothing_runs(paid, treasurer):  # noqa: F811
    assert Setting.objects.get(key=manual_corrections.SWITCH).initial_value is False
    with pytest.raises(Http404):
        revert(paid, treasurer)
    client = admin_client(treasurer)
    assert client.post(reverse(URL, args=[paid.pk]), {"reason": REASON}).status_code == 404
    assert client.get(reverse(URL, args=[paid.pk])).status_code == 404
    assert LINK not in client.get(reverse(LIST)).content.decode()
    assert Charge.objects.get(pk=paid.charge_id).status == Charge.Status.PAID
    assert not hasattr(Payment.objects.get(pk=paid.pk), "cancellation")


@pytest.mark.usefixtures("switch_on")
def test_p_333_a_everything_at_once_without_editing_anything(paid, treasurer, fee):  # noqa: F811
    income = Movement.objects.get(payment=paid, kind=Movement.Kind.INCOME)
    before = (income.amount_cents, income.direction, income.value_date, paid.amount_cents)
    charge = revert(paid, treasurer)
    assert charge.status == Charge.Status.PENDING
    paid.refresh_from_db()
    income.refresh_from_db()
    # El pagament i l'ingrés no canvien: una anul·lació i un contramoviment.
    assert (income.amount_cents, income.direction, income.value_date, paid.amount_cents) == before
    assert paid.cancellation.reason == REASON and paid.cancellation.cancelled_by == treasurer
    reversal = Movement.objects.get(reverses=income)
    assert reversal.kind == Movement.Kind.REVERSAL and reversal.amount_cents == income.amount_cents
    assert reversal.direction != income.direction and reversal.reason == REASON
    attempt = PaymentAttempt.objects.get(charge=charge, method=PaymentAttempt.Method.MANUAL)
    assert attempt.status == PaymentAttempt.Status.CANCELLED
    assert ReceiptCancellation.objects.get(receipt__attempt=attempt).note == f"P-12: {REASON}"
    # La quota: el soci no canvia sol (P-110) i qui edita les quotes rep l'avís.
    assert Member.objects.get(pk=fee.member_id).status == Member.Status.ACTIVE
    notice = AuditEntry.objects.get(action="members.fee.treasurer_notified", target_id=str(fee.pk))
    assert notice.details["event"] == manual_corrections.NOTICE_MANUAL_REVERTED


def test_the_audit_log_says_who_why_and_the_previous_value(switch_on, paid, treasurer):  # noqa: F811
    revert(paid, treasurer)
    entry = AuditEntry.objects.get(
        action="charges.status_changed", target_id=str(paid.charge_id), new_value="pending"
    )
    assert entry.old_value == "paid" and entry.reason == REASON
    assert entry.actor_account == treasurer and entry.details["origin"] == "P-333"
    assert AuditEntry.objects.filter(action="charges.payment_cancelled", reason=REASON).exists()
    assert AuditEntry.objects.filter(action=services.MOVEMENT_REVERSED, reason=REASON).exists()


def test_a_reason_is_required_and_m14_only(switch_on, paid, make_admin):  # noqa: F811
    with pytest.raises(ValidationError):
        revert(paid, make_admin("treasurer"), reason="  ")
    with pytest.raises(Http404):
        revert(paid, make_admin("secretary"))
    client = admin_client(make_admin("secretary"))
    assert client.post(reverse(URL, args=[paid.pk]), {"reason": REASON}).status_code == 404
    assert Charge.objects.get(pk=paid.charge_id).status == Charge.Status.PAID


@pytest.mark.usefixtures("switch_on")
def test_sending_it_again_does_not_make_a_second_correction(paid, treasurer):  # noqa: F811
    client = admin_client(treasurer)
    url = reverse(URL, args=[paid.pk])
    assert client.post(url, {"reason": REASON}).status_code == 302
    counts = (Movement.objects.count(), AuditEntry.objects.count())
    again = client.post(url, {"reason": REASON})
    assert again.status_code == 200 and "ja està anul·lat" in again.content.decode()
    assert (Movement.objects.count(), AuditEntry.objects.count()) == counts
    with pytest.raises(ValidationError):
        revert(paid, treasurer)


def test_all_or_nothing(switch_on, paid, treasurer):  # noqa: F811
    # Una devolució registrada després de l'anul·lació del pagament: tot es desfà.
    RefundRequest.objects.create(
        payment=paid, amount_cents=100, reason="Prova", key="00000000-0000-0000-0000-000000000017",
        channel=RefundRequest.Channel.BANK, requested_by=treasurer,
    )  # fmt: skip
    counts = (Movement.objects.count(), AuditEntry.objects.count())
    with pytest.raises(ValidationError):
        revert(paid, treasurer)
    assert Charge.objects.get(pk=paid.charge_id).status == Charge.Status.PAID
    assert not hasattr(Payment.objects.get(pk=paid.pk), "cancellation")
    assert (Movement.objects.count(), AuditEntry.objects.count()) == counts


def test_a_payment_that_is_not_manual_has_no_action(switch_on, fee, treasurer):  # noqa: F811
    payment = Payment.objects.create(
        charge=fee.charge, method=Payment.Method.TRANSFER, origin=Payment.Origin.RECONCILIATION,
        amount_cents=fee.charge.amount_cents,
    )  # fmt: skip
    with pytest.raises(ValidationError):
        revert(payment, treasurer)
    client = admin_client(treasurer)
    assert client.post(reverse(URL, args=[payment.pk]), {"reason": REASON}).status_code == 404


@pytest.mark.usefixtures("switch_on")
def test_the_list_shows_the_action_to_m14_only(paid, treasurer, make_admin):  # noqa: F811
    assert LINK in admin_client(treasurer).get(reverse(LIST)).content.decode()
    board = admin_client(make_admin("administrator", without=["core.charges.record_manual"]))
    assert LINK not in board.get(reverse(LIST)).content.decode()
    page = admin_client(treasurer).get(reverse(URL, args=[paid.pk]))
    assert page.status_code == 200 and "Sí, anul·la el pagament" in page.content.decode()
    assert ">Torna als pagaments</a>" in page.content.decode()  # ENC-038


def test_the_fee_editors_notice_says_what_happened():
    from django.template.loader import render_to_string

    context = {"event": manual_corrections.NOTICE_MANUAL_REVERTED, "member_number": 1954}
    subject = render_to_string("emails/avis-quota-tresorer.ca.subject.txt", context)
    assert "Pagament a mà anul·lat: soci número 1954" in subject
    body = render_to_string("emails/avis-quota-tresorer.ca.txt", context)
    assert "pagament registrat a mà" in body and "P-110" not in body  # cap codi intern
