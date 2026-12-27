"""ENC-131: la fitxa d'un pagament al navegador. Una inscripció pagada a la segona: el tresorer
l'obre des del llistat, veu què ha passat i els dos intents, i passa a l'altre; sense P4 no hi ha
cap nom. Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.accounts.models import Account
from apps.activities.tests.test_charge_paid import enrolment
from apps.payments import checkout, processing
from apps.payments.models import PaymentAttempt, ProviderEvent
from apps.payments.providers import base
from conftest import PASSWORD

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
NAME = "Participant Prova"


def try_to_pay(charge, account, method, status, digit):
    """El camí de debò: l'intent, l'ordre al proveïdor de proves i la seva notificació."""
    start = checkout.start_payment(charge, method, account)
    attempt = PaymentAttempt.objects.get(pk=start.attempt_id)
    event = ProviderEvent.objects.create(
        provider_code=attempt.provider_code, external_id=f"e2e-131-{digit}",
        payload_hash=digit * 64, order_id=attempt.provider_order_id, event_type=status,
        amount_cents=attempt.amount_cents, currency="EUR",
    )  # fmt: skip
    assert processing.process_notification(event.pk) == ProviderEvent.Result.PROCESSED
    attempt.refresh_from_db()
    return attempt


@pytest.fixture
def paid(transactional_db):
    charge = enrolment(make_admin("cursos.prova", "courses_manager")).charge
    account = Account.objects.create_personal(charge.person, "part.prova@example.org", PASSWORD)
    account.status = Account.Status.ACTIVE
    account.save()
    try_to_pay(charge, account, "bizum", base.EXPIRED, "1")
    return try_to_pay(charge, account, "card", base.PAID, "2")


def test_the_treasurer_opens_a_payment_and_its_other_try(page, live_server, paid, review):
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    page.goto(f"{live_server.url}{reverse('administration:payments_list')}")
    review("llistat-amb-enllac")
    row = page.get_by_role("row").filter(has_text="Pagat")
    row.get_by_role("link", name=paid.charge.concept, exact=True).click()
    expect(page.get_by_role("heading", level=1)).to_contain_text(paid.charge.concept)
    expect(page.get_by_role("main")).to_contain_text(NAME)
    steps = page.locator("ol.tramite > li")
    expect(steps).to_have_count(4)
    expect(steps.last).to_contain_text(f"Rebut {paid.receipt.number}")
    expect(page.get_by_role("link", name="Torna els diners")).to_be_visible()
    review("fitxa-pagat")

    page.get_by_role("link", name="Bizum").click()
    expect(steps.last).to_contain_text("Caducat")
    expect(page.get_by_role("link", name="Torna els diners")).to_have_count(0)
    review("fitxa-caducat")


def test_without_p4_there_is_no_name(page, live_server, paid, review):
    admin = make_admin("administracio.prova", "administrator", without=["members.list"])
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:payments_detail', args=[paid.pk])}")
    expect(page.get_by_role("heading", name="Què ha passat")).to_be_visible()
    expect(page.get_by_role("main")).not_to_contain_text(NAME)
    review("fitxa-sense-noms")
