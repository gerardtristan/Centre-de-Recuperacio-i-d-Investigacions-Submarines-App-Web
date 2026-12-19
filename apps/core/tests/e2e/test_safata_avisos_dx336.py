"""T-DX-336 (ENC-003; P-1200 = A): els wireframes de la safata d'avisos, a l'àrea del soci i a
l'Inici d'administració. Els cinc estats, el comptador que no existeix sense avisos, i la safata
sencera («Avisos per a tu»). Captures a 1280, 390 i 320 px, en clar i en fosc. Dades inventades."""

import re

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

# Els quatre estats que no tenen avisos sense llegir: ni comptador, ni punt, ni cap xifra.
QUIET = [0, 2, 3, 4]


def login_member(page, live_server, builder, member):
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()


def check_states(page):
    states = page.locator(".safata-estats").first.locator("figure.safata-estat")
    expect(states).to_have_count(5)
    for i in QUIET:  # sense avisos, tot llegit, error i sessió caducada: res que cridi l'atenció
        expect(states.nth(i).locator(".safata-comptador, .baliza-punt")).to_have_count(0)
        expect(states.nth(i)).not_to_contain_text(re.compile(r"\d+ sense llegir"))
    expect(states.nth(1).locator(".safata-comptador")).to_have_text("3 sense llegir")
    expect(states.nth(1).locator(".safata-fila")).to_have_count(3)
    expect(states.nth(3).get_by_role("alert")).to_contain_text("No hem pogut carregar els avisos")
    expect(states.nth(4).get_by_role("heading")).to_have_text("La sessió ha caducat")
    expect(states.nth(4).locator(".safata-fila, .safata-comptador")).to_have_count(0)


def check_menu(page, numbers, dots):
    """El número és un número (mai «0») i porta el significat com a text amagat; els punts són
    elements amb mida; i cap element de la resta de la pàgina fa soroll sense avisos."""
    menu = page.locator("section[aria-labelledby=sa-menu-h]")
    counters = menu.locator(".safata-comptador")
    expect(counters).to_have_count(numbers)
    for i in range(numbers):
        expect(counters.nth(i)).to_contain_text(re.compile(r"^[1-9]"))
        expect(counters.nth(i).locator(".visualment-amagat")).to_have_text("avisos sense llegir")
    expect(menu.locator(".baliza-punt")).to_have_count(dots)
    for i in range(dots):
        assert menu.locator(".baliza-punt").nth(i).bounding_box()["width"] > 0
    return menu


def test_member_wireframe_has_five_states_and_a_silent_counter(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_member(page, live_server, builder, member)
    page.goto(f"{live_server.url}/en-construccio/safata-avisos/")
    expect(page.get_by_role("heading", level=1)).to_have_text("Safata d'avisos: àrea del soci")
    check_states(page)
    # Punt a «El meu compte» i a «Més» (escriptori), número a les dues entrades «Avisos».
    menu = check_menu(page, numbers=2, dots=2)
    # El «+» del mòbil porta el punt amb anell, i el seu nom ho diu; sense avisos, el nom de sempre.
    dot = menu.locator(".safata-punt")
    expect(dot).to_have_count(1)
    assert dot.bounding_box()["width"] > 0
    expect(menu.get_by_label("Més opcions · hi ha avisos sense llegir")).to_have_count(1)
    quiet = menu.locator("figure.safata-estat").nth(3)  # la barra sense avisos
    expect(quiet.locator(".safata-punt, .baliza-punt, .safata-comptador")).to_have_count(0)
    expect(quiet.get_by_label("Més opcions", exact=True)).to_have_count(1)
    review("safata-avisos-soci")


def test_admin_wireframe_is_inside_the_administration(page, live_server, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    administrator = make_admin("administracio.prova", "administrator")
    login_admin(page, live_server.url, administrator.login)
    page.goto(f"{live_server.url}/gestio/en-construccio/safata-avisos-admin/")
    expect(page.locator("#barra-lateral")).to_be_visible()  # el marc és el de l'administració
    expect(page.get_by_role("heading", level=1)).to_have_text(
        "Safata d'avisos: Inici d'administració"
    )
    check_states(page)
    menu = check_menu(page, numbers=1, dots=1)  # el punt és al botó «Menú» del mòbil
    expect(menu.locator(".boto .baliza-punt")).to_have_count(1)
    review("safata-avisos-admin")


def test_the_whole_tray_has_the_notices_for_you_and_opening_one_does_not_read_it(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_member(page, live_server, builder, member)
    page.goto(f"{live_server.url}/en-construccio/avisos-junta/")
    mine = page.locator("section[aria-labelledby=ap-personals-h]")
    items = mine.locator("details.apoderado-avis")
    expect(items).to_have_count(3)
    expect(mine.locator(".estat-info")).to_have_count(2)  # «Nou»
    expect(mine.locator(".es-llegit .estat-neutre")).to_have_text("Llegit")
    second = items.nth(1)
    second.locator("summary").click()
    expect(second).to_have_attribute("open", "")
    expect(second.locator(".estat-info")).to_have_text("Nou")  # obrir-lo no el marca (un GET)
    expect(second.get_by_role("button", name="Marca com a llegit")).to_be_visible()
    expect(items.nth(2).get_by_role("button", name="Marca com a llegit")).to_have_count(0)
    expect(page.locator("main .boto-principal")).to_have_count(1)  # T-DX-302: un sol principal
    review("safata-avisos-sencera")
