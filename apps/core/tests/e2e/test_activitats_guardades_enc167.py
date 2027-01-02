"""ENC-167 al navegador: una sòcia guarda una sortida des de la fitxa, la troba a «Activitats
guardades» i la treu. Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import saved, states
from apps.activities.tests.helpers import a_member, an_open_outing

from .conftest import make_admin
from .test_activitats_meves import log_in

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def test_a_member_saves_an_activity(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager, title="Sortida inventada a les illes")
    cancelled = an_open_outing(manager, title="Sortida inventada de nit")
    account = a_member("Sòcia")
    saved.save(account.person, cancelled.pk)
    states.cancel(cancelled, by=manager, reason="Mala mar")

    log_in(page, live_server, account)
    page.goto(f"{live_server.url}{reverse('activities:public_detail', args=[outing.pk])}")
    page.evaluate("window.seguim = true")
    page.get_by_role("button", name=re.compile("^Guarda.*a les illes")).focus()
    page.keyboard.press("Enter")
    expect(page.get_by_role("button", name="Treu-la de les guardades")).to_be_visible()
    expect(page.locator(".guarda-cinta").first).to_have_css("height", "32px")  # la cinta es queda
    assert page.evaluate("window.seguim")  # sense recarregar
    review("guardades-fitxa")
    page.goto(f"{live_server.url}{reverse('activities:public_list')}")
    expect(page.get_by_role("button", name="Treu-la de les guardades")).to_be_visible()
    review("guardades-cataleg")
    page.goto(f"{live_server.url}{reverse('activities:mine')}")
    page.get_by_role("link", name="Activitats guardades").click()
    card = page.locator("section", has=page.get_by_role("heading", name="Sortida inventada de nit"))
    expect(card.get_by_text("Cancel·lada")).to_be_visible()
    expect(card.get_by_role("link")).to_have_count(0)
    review("guardades-llista")
    page.get_by_role("button", name=re.compile("^Treu-la.*a les illes")).click()
    expect(page.get_by_role("heading", name="Sortida inventada a les illes")).to_have_count(0)


def test_without_an_account_the_browser_remembers_and_hands_them_over(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    an_open_outing(manager, title="Sortida inventada a les illes")
    account = a_member("Sòcia")

    page.goto(f"{live_server.url}{reverse('activities:public_list')}")
    offer = page.locator("[data-guardades-oferta]")
    expect(offer).to_be_hidden()
    page.get_by_role("button", name=re.compile("^Guarda.*a les illes")).click()
    expect(offer.get_by_role("link", name="Crea el compte")).to_be_visible()
    review("guardades-sense-compte")
    page.reload()
    expect(page.get_by_role("button", name="Treu-la de les guardades")).to_be_visible()

    log_in(page, live_server, account)
    page.wait_for_function("() => !localStorage.getItem('cris-guardades')")
    page.goto(f"{live_server.url}{reverse('activities:saved')}")
    expect(page.get_by_role("heading", name="Sortida inventada a les illes")).to_be_visible()


def test_a_failed_save_leaves_the_button_alive(page, live_server, transactional_db, page_checks):
    page_checks.ignore("ERR_ABORTED")  # la resposta que no és el 204 es descarta sense llegir
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager, title="Sortida inventada a les illes")
    log_in(page, live_server, a_member("Sòcia"))
    page.goto(f"{live_server.url}{reverse('activities:public_detail', args=[outing.pk])}")
    save = f"**{reverse('activities:save', args=[outing.pk])}"
    page.route(save, lambda route: route.fulfill(status=200, body=""))  # no és el 204
    # L'enviament de sempre navega; aquí es queda, com qui torna enrere a la mateixa pàgina.
    page.evaluate("HTMLFormElement.prototype.submit = () => {}")
    for _click in range(2):
        with page.expect_response(save, timeout=5000):
            page.get_by_role("button", name=re.compile("^Guarda.*a les illes")).click()
