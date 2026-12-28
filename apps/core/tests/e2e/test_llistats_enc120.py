"""ENC-120 (decisió 134): el llistat de socis i el de pagaments amb el servei comú, al navegador.
Es busca, s'ordena i es passa de pàgina sense que el text surti a cap adreça ni quedi desat al
navegador; sense JavaScript fa el mateix. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Person
from apps.members.tests.test_roster import make_member

from .conftest import login_admin, make_admin
from .test_pagaments_llistat import S, attempt

pytestmark = pytest.mark.e2e


@pytest.fixture
def club(transactional_db, monkeypatch):
    monkeypatch.setattr("apps.core.listing.PER_PAGE", 2)
    for number, first in ((1, "Núria"), (2, "Biel"), (3, "Àlex")):
        make_member(number, first, "García Inventat")
    make_member(4, "Pau", "Altre")
    return make_admin("secretaria.llistats", "secretary")


def rows(page):
    return page.locator("#llistat tbody th[scope=row]")


def walk(page):
    """Busca «garcia», ordena de més a menys i passa de pàgina."""
    page.get_by_label("Nom, número o document").fill("garcia")
    page.keyboard.press("Enter")
    # Sense JavaScript, cada pas torna a carregar la pàgina sencera.
    expect(page.locator("#llistat-resum")).to_have_text("3 socis", timeout=15_000)
    expect(rows(page)).to_have_count(2)
    page.get_by_role("columnheader", name="Número").get_by_role("button").click()
    expect(page.locator("th[aria-sort=descending]")).to_contain_text("Número")
    expect(rows(page).first).to_contain_text("Àlex García Inventat")
    page.get_by_role("button", name="Següent").click()
    expect(page.get_by_text("Pàgina 2 de 2")).to_be_visible()
    expect(rows(page)).to_have_count(1)
    expect(rows(page).first).to_contain_text("Núria García Inventat")
    expect(page.get_by_label("Nom, número o document")).to_have_value("garcia")


def test_search_order_and_pages_without_the_text_in_any_address(page, live_server, club, review):
    login_admin(page, live_server.url, club.login)
    url = f"{live_server.url}{reverse('administration:members_list')}"
    page.goto(url)
    review("socis")
    asked = []
    page.on("request", lambda request: asked.append((request.url, request.headers)))
    walk(page)
    assert page.url == f"{url}?ordre=-numero"
    assert asked and "garcia" not in str(asked).lower()
    stored = page.evaluate("JSON.stringify([{...localStorage}, {...sessionStorage}])")
    assert "garc" not in stored.lower()
    review("socis-cerca")

    page.get_by_role("link", name="Fitxa").click()  # i tornar enrere no demana reenviar res
    expect(page.get_by_role("heading", level=1, name="Núria García Inventat")).to_be_visible()
    page.go_back()
    expect(page.locator("#llistat-resum")).to_have_text("4 socis")
    page.get_by_role("link", name="Treu els filtres").wait_for(state="detached")

    page.get_by_label("Data d'alta: des del").fill("2026-02-02")
    page.get_by_label("Fins al").fill("2026-01-01")
    page.get_by_role("button", name="Filtra").click()
    expect(page.get_by_text("La data final és anterior a la inicial.")).to_be_visible()
    review("socis-dates-girades")
    page.get_by_role("link", name="Treu els filtres").click()
    expect(page.get_by_label("Fins al")).to_have_value("")


def test_the_same_without_javascript(page, live_server, club):
    login_admin(page, live_server.url, club.login)
    context = page.context.browser.new_context(
        java_script_enabled=False, storage_state=page.context.storage_state()
    )
    plain = context.new_page()
    plain.goto(f"{live_server.url}{reverse('administration:members_list')}")
    walk(plain)
    assert "garcia" not in plain.url
    context.close()


def test_an_error_keeps_the_table_and_can_be_tried_again(page, live_server, club, page_checks):
    login_admin(page, live_server.url, club.login)
    path = reverse("administration:members_list")
    page.goto(f"{live_server.url}{path}")
    page_checks.expect(500, path)
    page_checks.ignore("Response Status Error Code 500")  # el missatge de l'HTMX a la consola
    page.route(f"**{path}", lambda route: route.fulfill(status=500, body=""))
    page.get_by_label("Nom, número o document").fill("altre")
    page.get_by_role("button", name="Filtra").click()
    error = page.get_by_role("alert").filter(has_text="No hem pogut carregar la llista.")
    expect(error).to_be_visible()
    expect(rows(page)).to_have_count(2)
    page.unroute(f"**{path}")
    page.get_by_role("button", name="Torna-ho a provar").click()
    expect(rows(page)).to_have_count(1)
    expect(error).to_be_hidden()


def test_what_is_typed_while_the_list_loads_is_kept(page, live_server, club):
    login_admin(page, live_server.url, club.login)
    path = reverse("administration:members_list")
    page.goto(f"{live_server.url}{path}")
    waiting = []
    page.route(f"**{path}", lambda route: waiting.append(route))
    search = page.get_by_label("Nom, número o document")
    search.fill("gar")
    with page.expect_request(f"**{path}"):
        search.press("Enter")
    page.get_by_label("Estat del soci").select_option(label="Actiu")
    search.focus()
    page.keyboard.press("End")
    page.keyboard.type("XYZ")
    waiting[0].continue_()
    expect(page.locator("#llistat-resum")).to_have_text("3 socis")  # la resposta de «gar»
    page.keyboard.type("!")
    expect(search).to_have_value("garXYZ!")
    expect(page.get_by_label("Estat del soci")).to_have_value("active")
    notice = page.get_by_text("Hi ha filtres sense aplicar")
    expect(notice).to_be_visible()
    page.unroute(f"**{path}")
    page.get_by_role("button", name="Filtra").click()
    expect(notice).to_be_hidden()


def test_the_keyboard_stays_in_the_pages(page, live_server, club):
    login_admin(page, live_server.url, club.login)
    page.goto(f"{live_server.url}{reverse('administration:members_list')}")
    # Amb l'espera de l'HTMX allargada, una tecla ràpida no es pot avançar mai a la barra nova.
    page.evaluate("htmx.config.defaultSettleDelay = 400")
    page.locator("#llistat-seguent").press("Enter")
    expect(page.get_by_text("Pàgina 2 de 2")).to_be_visible()
    expect(page.locator("#llistat-anterior")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.get_by_text("Pàgina 1 de 2")).to_be_visible()
    expect(page.locator("#llistat-seguent")).to_be_focused()


def test_the_export_menu_still_closes_after_a_search(page, live_server, club):
    login_admin(page, live_server.url, club.login)
    page.goto(f"{live_server.url}{reverse('administration:members_list')}")
    page.get_by_label("Nom, número o document").fill("altre")
    page.get_by_role("button", name="Filtra").click()
    expect(rows(page)).to_have_count(1)
    menu = page.locator("details.menu-exporta")
    menu.locator("summary").click()
    expect(menu).to_have_attribute("open", "")
    page.keyboard.press("Escape")
    expect(menu).not_to_have_attribute("open", "")


def test_an_export_with_wrong_dates_shows_the_error(page, live_server, club, review):
    login_admin(page, live_server.url, club.login)
    url = f"{live_server.url}{reverse('administration:members_list')}"
    page.goto(f"{url}?des_de=2026-02-02&fins_a=2026-01-01")
    page.locator("details.menu-exporta summary").click()
    page.get_by_role("button", name="CSV (.csv)").click()
    page.wait_for_url(f"**{reverse('administration:members_export')}")
    expect(page.get_by_text("La data final és anterior a la inicial.")).to_be_visible()
    review("socis-exporta-error")
    page.get_by_label("Fins al").fill("2026-03-01")  # la barra torna a ser la del llistat
    page.get_by_role("button", name="Filtra").click()
    page.wait_for_url(f"{url}?*")


def test_payments(page, live_server, transactional_db, review):
    pere = Person.objects.create(first_name="Pere", last_name="García Inventat", origin="web")
    anna = Person.objects.create(first_name="Anna", last_name="Altra Inventada", origin="web")
    attempt(pere, "Quota 2027 (prova)", S.IN_PROGRESS)
    attempt(anna, "Curs d'iniciació (prova)", S.IN_PROGRESS)
    treasurer = make_admin("tresoreria.llistats", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    url = f"{live_server.url}{reverse('administration:payments_list')}"
    page.goto(url)
    review("pagaments")
    page.get_by_label("Concepte, import, referència o pagador").fill("garcia")
    page.get_by_role("button", name="Filtra").click()
    expect(page.locator("#llistat-resum")).to_have_text("1 intent")
    expect(page.locator("#llistat tbody tr")).to_contain_text("Quota 2027 (prova)")
    page.get_by_role("columnheader", name="Import").get_by_role("button").click()
    expect(page.locator("th[aria-sort=ascending]")).to_contain_text("Import")
    expect(page.locator("#llistat-resum")).to_have_text("1 intent")
    assert page.url == f"{url}?ordre=import"
    review("pagaments-cerca")
