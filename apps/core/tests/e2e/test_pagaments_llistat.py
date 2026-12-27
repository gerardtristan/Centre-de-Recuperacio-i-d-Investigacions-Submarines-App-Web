"""Llistat de pagaments i «a revisar» al navegador (T-M05b-16 i 16b; B6). Un intent «a revisar» i un
altre en curs; el tresorer entra, veu el motiu i el pagador, i filtra per estat. Pantalles a 1280,
390 i 320 px (clar i fosc). Només dades inventades.
"""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import audit, charges
from apps.core.models import Person
from apps.payments import attempts, processing
from apps.payments.models import PaymentAttempt

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e
S = PaymentAttempt.Status
SYSTEM = audit.system("proves-e2e")


def attempt(person, concept, status):
    charge = charges.create_charge(
        person, kind="fee", amount_cents=9000, concept=concept, origin="members", by=SYSTEM
    )
    found = attempts.create_attempt(charge, PaymentAttempt.Method.CARD)
    found = attempts.transition(found, S.IN_PROGRESS, by=SYSTEM)
    if status == S.TO_REVIEW:
        reason = "L'import de la notificació no quadra (prova)"
        found = attempts.transition(found, S.TO_REVIEW, by=SYSTEM, reason=reason)
    return found


def test_treasurer_sees_what_to_review_and_filters(page, live_server, transactional_db, review):
    person = Person.objects.create(first_name="Pere", last_name="Prova Inventat", origin="web")
    attempt(person, "Quota 2027 (prova)", S.TO_REVIEW)
    attempt(person, "Quota d'un altre soci (prova)", S.IN_PROGRESS)
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    # Hi arriba pel menú (T-DX-47): l'entrada només surt amb B6.
    entry = menu_entry(page, "Pagaments")
    entry.click()
    expect(page.get_by_role("heading", name="Llistat de pagaments")).to_be_visible()
    expect(page).to_have_url(f"{live_server.url}{reverse('administration:payments_list')}")
    expect(entry).to_have_attribute("aria-current", "page")
    to_review = page.get_by_role("table", name="1 intent de pagament a revisar")
    expect(to_review).to_contain_text("L'import de la notificació no quadra (prova)")
    expect(to_review).to_contain_text("Pere Prova Inventat")
    review("pagaments-a-revisar")
    expect(page.get_by_role("link", name="Revisa")).to_have_count(2)  # A revisar i Tots els intents

    page.get_by_label("Estat").select_option(label="En curs")
    page.get_by_role("button", name="Filtra").click()
    expect(page.get_by_text("1 intent, del més recent al més antic")).to_be_visible()
    expect(page.get_by_role("cell", name="Quota d'un altre soci (prova)")).to_be_visible()
    review("pagaments-filtrats")


def test_a_transfer_receipt_waits_for_the_open_card(page, live_server, transactional_db, review):
    """P-137 (B): la transferència ha arribat amb una targeta en curs; la pantalla diu que el rebut
    surt sol, i quan la targeta acaba ja no hi és."""
    person = Person.objects.create(first_name="Pere", last_name="Prova Inventat", origin="web")
    card = attempt(person, "Quota 2027 (prova)", S.IN_PROGRESS)
    charges.record_payment(card.charge, method="transfer", origin="reconciliation", by=SYSTEM)
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    page.goto(f"{live_server.url}{reverse('administration:payments_list')}")
    waiting = page.get_by_role("table", name="1 transferència conciliada sense rebut")
    expect(waiting).to_contain_text("Quota 2027 (prova)")
    expect(page.get_by_text("El rebut de la transferència surt sol quan acaba")).to_be_visible()
    review("transferencia-espera-el-rebut")

    attempts.transition(card, S.FAILED, by=SYSTEM)
    page.reload()
    expect(page.get_by_role("heading", name="Llistat de pagaments")).to_be_visible()
    expect(waiting).to_have_count(0)


def test_treasurer_closes_an_attempt_to_review(page, live_server, transactional_db, review):
    """T-M05b-16b i 16c; P0-6b: «Revisa», la pàgina amb l'esperat i el notificat, la nota
    obligatòria, i l'intent «fallit» passa a «Tancats» sense moure diners."""
    person = Person.objects.create(first_name="Pere", last_name="Prova Inventat", origin="web")
    attempt(person, "Quota 2027 (prova)", S.TO_REVIEW)
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    page.goto(f"{live_server.url}{reverse('administration:payments_list')}")
    review("pagaments-llistat")
    # N'hi ha un a cada taula (A revisar i Tots els intents).
    page.get_by_role("link", name="Revisa").first.click()
    expect(page.get_by_role("heading", name="Revisa un pagament")).to_be_visible()
    compared = page.get_by_role("table", name="Què s'esperava i què ha notificat el proveïdor")
    expect(compared).to_contain_text("90,00 €")
    expect(page.get_by_role("button", name="Marca com a pagat")).to_be_visible()
    review("revisar-pagament")
    page.get_by_role("button", name="Marca com a fallit").click()
    expect(page.get_by_text("Cal una nota per tancar-lo.").first).to_be_visible()
    review("tancar-a-revisar")

    page.get_by_label("Nota").fill("Ordre denegada al proveïdor (prova)")
    page.get_by_role("button", name="Marca com a fallit").click()
    expect(page.get_by_text("Intent tancat com a fallit. No s'ha mogut cap diner.")).to_be_visible()
    expect(page.get_by_text("No hi ha cap pagament a revisar.")).to_be_visible()
    closed = page.get_by_role(
        "table", name="1 intent a revisar tancat, del més recent al més antic"
    )
    expect(closed).to_contain_text("Ordre denegada al proveïdor (prova)")
    expect(closed).to_contain_text("Fallit")
    expect(closed).to_contain_text("Tresoreria Prova")  # el nom, mai el login
    expect(closed).not_to_contain_text("tresoreria.prova")
    review("a-revisar-tancats")


def test_treasurer_marks_an_unpaid_saved_card_fee_as_reviewed(
    page, live_server, transactional_db, review
):
    """P-406: la quota que la targeta guardada no ha cobrat (sense intent) surt a «a revisar»;
    «Revisada» demana una nota i la treu de la llista sense moure diners."""
    person = Person.objects.create(first_name="Pere", last_name="Prova Inventat", origin="web")
    charge = charges.create_charge(
        person, kind="fee", amount_cents=9000, concept="Quota 2027 (prova)", origin="members",
        by=SYSTEM,
    )  # fmt: skip
    reason = "El club ha aturat el cobrament amb la targeta guardada."
    audit.record(processing.TO_REVIEW, actor=SYSTEM, target=charge, reason=reason)
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    page.goto(f"{live_server.url}{reverse('administration:payments_list')}")
    listed = page.get_by_role("table", name="1 quota que la targeta guardada no ha cobrat")
    expect(listed).to_contain_text(reason)
    expect(listed).to_contain_text("Pere Prova Inventat")
    review("quota-no-cobrada-a-revisar")

    page.get_by_role("link", name="Revisada").click()
    expect(page.get_by_role("heading", name="Revisa una quota no cobrada")).to_be_visible()
    # L'estat amb l'etiqueta d'estat (`estat estat-avis`), com a la resta de pantalles.
    expect(page.locator(".dades-soci .estat.estat-avis")).to_have_text("◷ Pendent")
    page.get_by_role("button", name="Sí, revisada").click()
    expect(page.get_by_text("Cal una nota per tancar-lo.").first).to_be_visible()
    review("quota-no-cobrada-revisar")

    page.get_by_label("Nota").fill("El soci pagarà amb l'enllaç (prova)")
    page.get_by_role("button", name="Sí, revisada").click()
    expect(page.get_by_text("Càrrec revisat. No s'ha mogut cap diner.")).to_be_visible()
    expect(page.get_by_text("No hi ha cap pagament a revisar.")).to_be_visible()


def test_without_m14_the_treasurer_marks_it_paid(page, live_server, transactional_db, review):
    """P0-6b (F5): l'administrador (B6 amb edició, sense M14) no té «Marca com a pagat»: la pàgina
    diu que ho fa el tresorer. El servidor el rebutja igualment (`test_revisar_pagament.py`)."""
    person = Person.objects.create(first_name="Pere", last_name="Prova Inventat", origin="web")
    attempt(person, "Quota 2027 (prova)", S.TO_REVIEW)
    admin = make_admin(
        "administracio.prova", "administrator", without=["core.charges.record_manual"]
    )

    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:payments_list')}")
    page.get_by_role("link", name="Revisa").first.click()
    expect(page.get_by_text("Això ho fa el tresorer")).to_be_visible()
    expect(page.get_by_role("button", name="Marca com a pagat")).to_have_count(0)
    expect(page.get_by_role("button", name="Marca com a fallit")).to_be_visible()
    review("revisar-sense-m14")
