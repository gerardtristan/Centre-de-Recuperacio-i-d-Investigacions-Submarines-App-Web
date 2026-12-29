"""T-DX-341 (P-1126 A) i ENC-152: «Despeses» és una entrada amb pestanyes i cada pantalla del
material és una entrada; l'instructor no en veu cap. Pantalles a
1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.conf import settings
from playwright.sync_api import expect

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

ADMIN = settings.ADMIN_URL_PATH


def menu_link(page, name):
    return page.locator("#barra-lateral a", has_text=name)


def open_entry(page, live_server, name):
    """L'entrada del menú porta a la primera pestanya; el grup és plegat fins que s'hi entra."""
    page.goto(f"{live_server.url}{menu_link(page, name).get_attribute('href')}")


def tabs(page):
    return page.get_by_role("navigation", name="Pestanyes d'aquesta secció")


def test_the_treasurer_has_one_expenses_entry_with_three_tabs(
    page, live_server, transactional_db, review
):
    login_admin(page, live_server.url, make_admin("tresorer.prova", "treasurer").login)
    expect(menu_link(page, "Despesa nova")).to_have_count(0)
    open_entry(page, live_server, "Despeses")
    expect(tabs(page).get_by_role("link")).to_have_text(["Llistat", "Nova", "Sense factura"])
    expect(page.locator("main").get_by_role("link", name="Despesa nova")).to_be_visible()
    review("despeses-llistat")
    tabs(page).get_by_role("link", name="Nova").click()
    expect(page.get_by_role("heading", name="Registra una despesa")).to_be_visible()
    review("despeses-nova")
    tabs(page).get_by_role("link", name="Sense factura").click()
    expect(tabs(page).locator("[aria-current=page]")).to_have_text("Sense factura")
    review("despeses-sense-factura")


def test_each_material_screen_is_an_entry_without_tabs(page, live_server, transactional_db, review):
    """ENC-152 (decisió 134): «Tarifes i plantilles» desapareix."""
    login_admin(page, live_server.url, make_admin("material.prova", "equipment_manager").login)
    expect(menu_link(page, "Tarifes i plantilles")).to_have_count(0)
    for name, shot in (("Llistes de material", "llistes"), ("Centres de busseig", "centres")):
        open_entry(page, live_server, name)
        expect(page.get_by_role("heading", name=name, level=1)).to_be_visible()
        expect(tabs(page)).to_have_count(0)
        review(f"material-{shot}")


def test_the_instructor_sees_neither_entry(page, live_server, transactional_db, review):
    login_admin(page, live_server.url, make_admin("instructor.prova", "instructor").login)
    for name in ("Despeses", "Llistes de material", "Centres de busseig"):
        expect(menu_link(page, name)).to_have_count(0)
    page.goto(f"{live_server.url}/{ADMIN}/")
    review("instructor-inici")
