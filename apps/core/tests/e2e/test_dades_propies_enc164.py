"""ENC-164 al navegador: la responsable de cursos i sortides crea un camp nou al catàleg i surt als
resultats d'una activitat de medi ambient. Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades
inventades."""

import re

import pytest
from playwright.sync_api import expect

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def test_the_manager_defines_a_field(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    login_admin(page, live_server.url, manager.login)
    menu_entry(page, "Catàleg de cursos").click()
    page.get_by_role("link", name="Dades pròpies").click()
    expect(menu_entry(page, "Catàleg de cursos")).to_have_attribute("aria-current", "page")
    expect(page.get_by_text("Encara no hi ha cap camp.")).to_be_visible()
    page.get_by_label("Nom").fill("Superfície netejada")
    page.get_by_label("Tipus de dada").select_option(label="Nombre")
    page.get_by_label("Unitat").fill("m²")
    page.get_by_label("On surt").select_option("results")
    page.get_by_label("Neteja").check()
    page.evaluate("scrollTo(0, 0)")  # la capçalera de la taula és fixa i taparia la fila
    review("dades-propies-camp-nou")
    page.get_by_role("button", name="Crea el camp").click()
    row = page.get_by_role("row", name=re.compile("Superfície netejada"))
    expect(row).to_contain_text("Nombre (m²)")
    review("dades-propies-llista")
    row.get_by_role("link", name=re.compile("^Canvia")).click()
    expect(page.get_by_role("heading", name="Canvia «Superfície netejada»")).to_be_visible()
    review("dades-propies-canvia")
