"""ENC-154 (§6.52): la pàgina d'inici, al mostrari. El camp gran porta el text a la finestra de la
cerca i no en queda res; les dreceres s'afegeixen, s'ordenen (arrossegant i amb el teclat) i es
treuen enviant el formulari al servidor, aquí simulat."""

import re
from types import SimpleNamespace
from urllib.parse import parse_qs

import pytest
from django.conf import settings as django_settings
from django.template.loader import render_to_string
from playwright.sync_api import expect

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_home_page_search_and_shortcuts(
    page, live_server, transactional_db, settings, review, page_checks
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_admin(page, live_server.url, make_admin("inici.prova", "equipment_manager").login)

    sent = []

    def save(route):
        if route.request.method != "POST":
            return route.continue_()
        sent.append(parse_qs(route.request.post_data))
        route.fulfill(status=200, content_type="text/html", body="<!doctype html><title>.</title>")

    preview = f"/{django_settings.ADMIN_URL_PATH}/en-construccio/inici-admin/"
    page.route(f"**{preview}", save)
    page.route(
        "**/inici-admin/resultats/",
        lambda route: route.fulfill(status=200, content_type="text/html", body=""),
    )
    page.goto(f"{live_server.url}{preview}")
    page_checks.ignore("inici-admin/resultats/ (net::ERR_ABORTED)")

    # El cercador, amb el cursor a dins; el que s'hi escriu passa a la finestra i no hi queda.
    field = page.locator("[data-cerca-inici] input")
    expect(field).to_be_focused()
    page.keyboard.type("llosa")
    dialog = page.get_by_role("dialog", name="Cerca-ho tot")
    expect(dialog.get_by_role("combobox")).to_have_value("llosa")
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(field).to_be_focused()
    expect(field).to_have_value("")
    review("inici")

    # Afegir: el formulari s'obre en una finestra i avisa de no posar dades de ningú.
    first = page.locator(".dreceres").first
    first.locator("summary.drecera-nova").press("Enter")
    add = page.get_by_role("dialog", name="Afegeix una drecera")
    expect(add).to_contain_text("No hi posis dades de ningú.")
    add.get_by_label("Adreça").fill("/gestio/socis/?estat=impagat")
    add.get_by_label("Nom").fill("Impagats")
    add.get_by_role("radio", name="Carpeta").check()
    review("inici-afegeix")
    page.keyboard.press("Escape")

    # Al màxim no hi ha botó d'afegir i es diu per què.
    full = page.locator(".dreceres").nth(2)
    expect(full.locator(".drecera-nova")).to_have_count(0)
    expect(full).to_contain_text("Ja en tens 24, el màxim.")

    # Ordenar arrossegant: s'envia l'ordre sencer.
    tiles = first.locator("li[data-id]")
    tiles.nth(0).drag_to(tiles.nth(1), target_position={"x": 100, "y": 40})
    page.wait_for_function("document.title === '.'")
    assert sent[-1]["id"] == ["2", "1", "3", "4", "5"]

    # Amb el teclat: «Avall» a la primera.
    page.goto(f"{live_server.url}{preview}")
    first.get_by_text("Ordena o treu dreceres").press("Enter")
    # El lector hi posa un espai davant dels dos punts (text amagat a part)
    first.get_by_role("button", name=re.compile(r"^Avall ?: Socis impagats$")).press("Enter")
    page.wait_for_function("document.title === '.'")
    assert sent[-1]["id"] == ["1"] and sent[-1]["move"] == ["down"]


def test_the_home_page_on_a_phone_does_not_steal_the_keyboard(
    browser, live_server, transactional_db, settings
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    context = browser.new_context(
        viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True
    )
    try:
        page = context.new_page()
        login_admin(page, live_server.url, make_admin("inici.mobil", "equipment_manager").login)
        page.goto(f"{live_server.url}/{django_settings.ADMIN_URL_PATH}/en-construccio/inici-admin/")
        field = page.locator("[data-cerca-inici] input")
        expect(field).to_be_visible()
        expect(field).not_to_be_focused()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    finally:
        context.close()


def test_make_a_shortcut_of_the_screen_you_are_on(
    page, live_server, transactional_db, settings, review
):
    """La peça és a la barra lateral quan hi ha la vista que desa; aquí s'hi posa a mà. El nom només
    es proposa a les pantalles del menú: a una fitxa queda buit."""
    login_admin(page, live_server.url, make_admin("inici.drecera", "equipment_manager").login)
    admin = f"/{django_settings.ADMIN_URL_PATH}/"

    def piece(path, query=""):
        screen = SimpleNamespace(path=path, get_full_path=path + query)
        menu = SimpleNamespace(entries=[SimpleNamespace(url=admin + "material/", label="Material")])
        context = {"add_url": admin + "dreceres/", "request": screen, "admin_nav": menu}
        return render_to_string("core/_fes_drecera.html", context)

    assert 'name="name" required maxlength="40" autocomplete="off" value=""' in piece(
        admin + "material/12/"
    )
    sent = []

    def save(route):
        sent.append(parse_qs(route.request.post_data))
        route.fulfill(status=200, content_type="text/html", body="<!doctype html><title>.</title>")

    page.route(f"**{admin}dreceres/", save)
    page.goto(f"{live_server.url}{admin}")
    page.evaluate(
        "html => document.querySelector('.lateral-compte').insertAdjacentHTML('beforebegin', html)",
        piece(admin + "material/", "?estat=reservat"),
    )
    page.locator(".lateral-drecera summary").press("Enter")
    dialog = page.get_by_role("dialog", name="Fes-ne una drecera")
    expect(dialog.get_by_label("Nom")).to_have_value("Material")
    expect(dialog).to_contain_text("No hi posis dades de ningú.")
    review("fes-drecera")
    dialog.get_by_role("button", name="Desa la drecera").click()
    page.wait_for_function("document.title === '.'")
    assert sent[0]["url"] == [admin + "material/?estat=reservat"] and sent[0]["name"] == [
        "Material"
    ]
