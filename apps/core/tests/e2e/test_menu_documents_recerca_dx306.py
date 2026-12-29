"""T-DX-306 (P-545, RN-M02-60) i ENC-147: els documents de recerca es pugen des de la pestanya
«Documents» de «Medi ambient», només amb AC14 amb edició; la junta (només consulta) no hi té el
formulari. Amagar-lo no és el control: la vista torna a exigir el permís. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def test_the_manager_reaches_the_upload_from_the_menu(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    login_admin(page, live_server.url, manager.login)
    expect(page.get_by_role("link", name="Documents de recerca")).to_have_count(0)
    menu_entry(page, "Medi ambient").click()
    tabs = page.get_by_role("navigation", name="Apartats de medi ambient")
    tabs.get_by_role("link", name="Documents").click()
    expect(page.get_by_role("heading", name="Puja un document de recerca")).to_be_visible()
    entry = page.locator("#barra-lateral").get_by_role("link", name="Medi ambient", exact=True)
    expect(entry).to_have_attribute("aria-current", "page")
    review("menu-documents-recerca")


def test_the_board_does_not_see_the_form(page, live_server, transactional_db):
    board = make_admin("junta.prova", "board")
    login_admin(page, live_server.url, board.login)
    url = reverse("administration:environment_overview", kwargs={"vista": "documents"})
    page.goto(f"{live_server.url}{url}")
    expect(page.get_by_role("heading", name="Documents de recerca")).to_be_visible()
    expect(page.get_by_role("heading", name="Puja un document de recerca")).to_have_count(0)
