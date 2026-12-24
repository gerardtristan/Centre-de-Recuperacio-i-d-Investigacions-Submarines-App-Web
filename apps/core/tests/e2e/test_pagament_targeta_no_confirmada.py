"""P0-5 de l'auditoria del disseny (F3; P-982, opció A, decisió 117), al navegador: un pagament
amb targeta que el banc no confirma. Proveïdor fals, entorn de proves, només dades inventades.

L'interruptor `payments.card_unconfirmed_review_enabled` és apagat a tot arreu; aquí l'encén la
prova. El soci va a la pàgina del proveïdor fals i torna sense pagar: «Estem confirmant». Passats
els minuts de l'ajust (la prova avança el rellotge de l'intent), HTMX hi posa «No tornis a pagar:
ho revisem i t'avisem», sense cap botó de pagar. L'escombrada de la cua deixa l'intent «a revisar»
i la pantalla diu el mateix."""

from datetime import timedelta

import pytest
from playwright.sync_api import expect

from apps.core import audit
from apps.core.models import Setting
from apps.payments import attempts, checkout, processing
from apps.payments.models import PaymentAttempt
from conftest import PASSWORD

from .test_pagament_targeta import CONFIRMING, EMAIL, POLL, pending  # noqa: F401

pytestmark = pytest.mark.e2e
DONT_PAY = "No tornis a pagar: ho revisem i t'avisem"


def test_p982_unconfirmed_card_payment_says_do_not_pay_again(
    page,
    live_server,
    pending,  # noqa: F811
    capture,
):
    Setting.objects.filter(key=checkout.CARD_REVIEW_ENABLED).update(initial_value=True)
    fee, base_url = pending, live_server.url
    page.goto(f"{base_url}/entrar/")
    page.get_by_label("Correu electrònic").fill(EMAIL)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{base_url}/socis/pagaments/{fee.charge.pk}/")
    status = page.locator("#estat-pagament")

    page.get_by_role("button", name="Paga amb targeta").click()
    page.get_by_role("button", name="Torna sense pagar").click()
    expect(status).to_contain_text(CONFIRMING)

    # Passen els 30 minuts de l'ajust sense cap confirmació del banc.
    attempt = PaymentAttempt.objects.get(charge=fee.charge)
    attempt.created_at -= timedelta(minutes=31)
    attempt.save(update_fields=["created_at"])
    expect(status).to_contain_text(DONT_PAY, timeout=POLL)
    expect(page.get_by_role("button", name="Paga amb targeta")).to_have_count(0)

    # L'escombrada de la cua: «a revisar», i la pantalla diu el mateix.
    assert checkout.review_unconfirmed_cards() == 1
    page.reload()
    expect(status).to_contain_text(DONT_PAY)
    expect(page.locator("#estat-pagament button")).to_have_count(0)
    capture("1-targeta-no-confirmada")
    attempt.refresh_from_db()
    assert attempt.status == PaymentAttempt.Status.TO_REVIEW

    # T-DX-261: l'inici diu el mateix i no hi posa «Paga ara» per a aquest càrrec.
    page.goto(f"{base_url}/")
    expect(page.locator("main")).to_contain_text(DONT_PAY)
    expect(page.locator("main").get_by_role("link", name="Paga ara")).to_have_count(0)
    capture("2-inici-targeta-no-confirmada")


def test_p1249_a_bizum_to_review_says_do_not_pay_again_with_the_switch_off(
    page,
    live_server,
    pending,  # noqa: F811
    capture,
):
    """ENC-102 (P-1249 A, decisió 132): un Bizum «a revisar» atura el soci sense VC-70, fins que el
    tresorer el tanca com a «fallit»."""
    fee, base_url, system = pending, live_server.url, audit.system("proves")
    attempt = attempts.create_attempt(fee.charge, "bizum")
    attempt = attempts.transition(attempt, PaymentAttempt.Status.IN_PROGRESS, by=system)
    processing.mark_for_review(attempt, None, "Sense resposta clara (prova)")
    page.goto(f"{base_url}/entrar/")
    page.get_by_label("Correu electrònic").fill(EMAIL)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page.locator("main")).to_contain_text(DONT_PAY)
    expect(page.locator("main").get_by_role("link", name="Paga ara")).to_have_count(0)
    capture("3-inici-bizum-a-revisar")
    page.goto(f"{base_url}/socis/pagaments/{fee.charge.pk}/")
    expect(page.locator("#estat-pagament")).to_contain_text(DONT_PAY)
    expect(page.locator("#estat-pagament button")).to_have_count(0)
    capture("4-bizum-a-revisar")

    attempts.transition(attempt, PaymentAttempt.Status.FAILED, by=system, reason="No cobrat")
    page.reload()
    expect(page.get_by_role("button", name="Paga amb targeta")).to_be_visible()
