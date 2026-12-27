"""ENC-070b (decisió 131). P-310 A: «Reenvia l'alternativa» des de «Quotes» de la fitxa del soci.
P-229 A: el soci veu al rebut la devolució anotada. Pantalles a 1280, 390 i 320 px. Només dades
inventades, amb el proveïdor fals."""

from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.core.models import OutgoingEmail, Payment
from apps.payments import refunds, returns
from apps.payments.models import PaymentAttempt
from apps.payments.tests.test_processing import notify
from conftest import PASSWORD

from .conftest import login_admin, make_admin
from .test_flux_primer_euro import run_queue
from .test_pagament_targeta import EMAIL, pending  # noqa: F401 (fixture)

pytestmark = pytest.mark.e2e


def test_the_alternative_is_resent_from_the_member_file(
    page,
    live_server,
    pending,  # noqa: F811
    review,
):
    treasurer = make_admin("tresoreria.prova", "treasurer")
    remind(pending)
    login_admin(page, live_server.url, treasurer.login)
    page.goto(live_server.url + reverse("administration:member_detail", args=[pending.member_id]))
    page.locator("#quotes > summary").click()  # ENC-123: les seccions surten plegades
    page.get_by_role("button", name="Reenvia l'alternativa").scroll_into_view_if_needed()
    review("fitxa-reenvia-alternativa")
    page.get_by_role("button", name="Reenvia l'alternativa").click()
    expect(page.get_by_role("status")).to_contain_text("Enllaç reenviat al correu de contacte.")
    assert OutgoingEmail.objects.filter(template=returns.ALTERNATIVE_TEMPLATE).count() == 1


def remind(fee):
    """Una quota que la targeta guardada (inventada i caducada) no ha pogut cobrar."""
    from apps.payments.models import SavedCard, SavedCardNotice

    card = SavedCard.objects.create(
        person=fee.member.person, provider_code="fake", provider_card_id="prova-070b",
        last4="0000", expiry_month=12, expiry_year=2025,
    )  # fmt: skip
    SavedCardNotice.objects.create(
        charge=fee.charge, card=card, case="card_closed", notified=True,
        tried_on=timezone.localdate(),
    )  # fmt: skip


def test_a_partial_refund_is_noted_on_the_receipt(
    page,
    live_server,
    pending,  # noqa: F811
    review,
):
    from apps.payments import checkout

    member = pending.member
    account = member.person.accounts.get(kind="personal")
    start = checkout.start_payment(pending.charge, "card", account)
    notify(PaymentAttempt.objects.get(pk=start.attempt_id))
    run_queue()
    refunds.refund(
        Payment.objects.get(), 2000, reason="Prova inventada", key=uuid4(),
        by=make_admin("tresoreria.prova", "treasurer"),
    )  # fmt: skip
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(EMAIL)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(live_server.url + reverse("payments:receipt", args=[start.attempt_id]))
    expect(page.locator("main")).to_contain_text("−20,00 €")
    review("rebut-amb-devolucio")
