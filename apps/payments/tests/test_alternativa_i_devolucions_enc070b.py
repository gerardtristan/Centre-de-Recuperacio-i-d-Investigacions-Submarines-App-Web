# ruff: noqa: F811
"""ENC-070b (decisió 131). P-310 A: «Reenvia l'alternativa» a «Quotes» de la fitxa del soci, només
amb B7 i només si el soci ja l'havia rebut. P-229 A i RN-M05b-17: en fer una devolució, el pagador
rep un correu amb l'import i el rebut la porta anotada. Proveïdor fals. Només dades inventades."""

from uuid import uuid4

import pytest
from django.urls import reverse

from apps.core.models import AuditEntry, OutgoingEmail, Payment, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments import checkout, refunds, resend, returns
from apps.payments.models import Receipt
from apps.payments.tests.test_processing import notify, run_queue
from apps.payments.tests.test_receipts import receipt_page
from apps.payments.tests.test_saved_card_charge import (  # noqa: F401 (fixtures)
    account,
    clean_orders,
    fee,
    member,
    only_attempt,
    saved,
)
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
BUTTON = "Reenvia l'alternativa"
POST = reverse("administration:payments_resend")
REASON = "Baixa del curs (motiu inventat)"


@pytest.fixture
def told(saved, fee):
    """La targeta guardada ha caducat i el soci ja ha rebut l'alternativa de pagament."""
    saved.expiry_month, saved.expiry_year = 12, 2025
    saved.save()
    checkout.charge_due_saved_cards()
    assert alternatives().count() == 1
    return fee


def alternatives():
    return OutgoingEmail.objects.filter(template=returns.ALTERNATIVE_TEMPLATE)


def file_of(member):
    return reverse("administration:member_detail", args=[member.pk])


def shown(account, member):
    return main_of(client_for(account).get(file_of(member)).content.decode())


def grant_b7(role):
    RolePermission.objects.create(
        role=Role.objects.get(code=role), permission_code=resend.RESEND, scope="all"
    )


# P-310 A


def test_p_310_a_the_secretary_with_b7_resends_it_from_the_member_file(told, member, make_admin):
    secretary = make_admin(R.SECRETARY)
    assert BUTTON not in shown(secretary, member)  # 095, P-244: comença sense B7
    denied = client_for(secretary).post(POST, {"carrec": told.charge_id, "fitxa": "1"})
    assert denied.status_code == 404 and alternatives().count() == 1

    grant_b7(R.SECRETARY)
    page = shown(secretary, member)
    assert BUTTON in page and "anna.prova@example.org" not in page.split("quotes-titol")[1]
    client = client_for(secretary)
    response = client.post(POST, {"carrec": told.charge_id, "fitxa": "1"})
    assert (response.status_code, response["Location"]) == (
        303,
        file_of(member) + "?obre=quotes",
    )
    assert "Enllaç reenviat al correu de contacte." in client.get(file_of(member)).content.decode()
    assert alternatives().count() == 2
    entry = AuditEntry.objects.get(action=resend.RESENT)
    assert entry.actor_account == secretary and entry.details == {"kind": "alternative"}


def test_p_310_a_only_what_the_member_had_already_received(fee, member, make_admin):
    """Una quota pendent de la qual no s'ha enviat res: no hi ha res per reenviar."""
    treasurer = make_admin(R.TREASURER)
    assert BUTTON not in shown(treasurer, member)
    client_for(treasurer).post(POST, {"carrec": fee.charge_id, "fitxa": "1"})
    assert not OutgoingEmail.objects.exists()


def test_without_the_mark_it_goes_back_to_the_list(told, make_admin):
    response = client_for(make_admin(R.TREASURER)).post(POST, {"carrec": told.charge_id})
    assert (response.status_code, response["Location"]) == (303, POST)


# P-229 A i RN-M05b-17


@pytest.fixture
def payment(fee, account):
    start = checkout.start_payment(fee.charge, "card", account)
    notify(only_attempt(fee))
    run_queue()
    assert start.attempt_id == Receipt.objects.get().attempt_id
    OutgoingEmail.objects.all().delete()
    return Payment.objects.get(charge=fee.charge)


def refund(payment, amount, by, key=None):
    return refunds.refund(payment, amount, reason=REASON, key=key or uuid4(), by=by)


def test_p_229_a_a_partial_refund_writes_the_payer_and_is_noted_on_the_receipt(
    payment, account, make_admin
):
    treasurer, key = make_admin(R.TREASURER), uuid4()
    refund(payment, 2000, treasurer, key)
    refund(payment, 2000, treasurer, key)  # el mateix formulari un altre cop: cap correu més
    receipt = Receipt.objects.get()
    [mail] = OutgoingEmail.objects.filter(template=refunds.PAYER_TEMPLATE)
    assert mail.to_address == "anna.prova@example.org"
    assert mail.subject == "T'hem tornat 20,00 €"  # l'assumpte plega els espais
    assert f"La devolució queda anotada al rebut {receipt.number}." in mail.body_text
    assert "tornen per on vas pagar" in mail.body_text
    assert REASON not in mail.body_text and REASON not in mail.subject  # el motiu és intern

    page = main_of(receipt_page(account, receipt.attempt).content.decode())
    assert "Devolució del " in page and "−20,00\xa0€" in page
    assert "Rebut anul·lat" not in page and ">Pagat<" in page


def test_p_229_a_the_refund_that_completes_it_cancels_the_receipt(payment, account, make_admin):
    treasurer = make_admin(R.TREASURER)
    refund(payment, 2000, treasurer)
    refund(payment, payment.amount_cents - 2000, treasurer)
    receipt = Receipt.objects.get()
    last = OutgoingEmail.objects.filter(template=refunds.PAYER_TEMPLATE).latest("pk")
    assert f"El rebut {receipt.number} queda anul·lat." in last.body_text
    page = main_of(receipt_page(account, receipt.attempt).content.decode())
    assert "Rebut anul·lat" in page and page.count("Devolució del ") == 2


def test_without_an_address_the_refund_is_done_all_the_same(payment, member, make_admin):
    member.person.contact_email = ""
    member.person.save()
    payment.refresh_from_db()
    assert refund(payment, 2000, make_admin(R.TREASURER)).status == "done"
    assert not OutgoingEmail.objects.filter(template=refunds.PAYER_TEMPLATE).exists()


def test_a_pending_refund_is_not_on_the_receipt_nor_in_a_mail(payment, make_admin, monkeypatch):
    from apps.payments.providers import base, fake

    def down(self, *args):
        raise base.ProviderError("caigut")

    monkeypatch.setattr(fake.FakeProvider, "refund", down)
    with pytest.raises(base.ProviderError):
        refund(payment, 2000, make_admin(R.TREASURER))
    assert refunds.done(payment.charge) == [] and not OutgoingEmail.objects.exists()
