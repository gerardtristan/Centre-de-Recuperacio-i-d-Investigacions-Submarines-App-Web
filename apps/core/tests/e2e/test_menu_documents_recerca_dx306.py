"""T-DX-306 (P-545, RN-M02-60): «Documents de recerca» al menú d'administració, a «Activitats»,
només per a qui té AC14 amb edició; la junta (només consulta) no el veu. Amagar-lo no és el
control: la vista torna a exigir el permís. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def test_the_manager_reaches_the_upload_from_the_menu(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    login_admin(page, live_server.url, manager.login)
    menu_entry(page, "Documents de recerca").click()
    # ENC-147: l'adreça d'abans porta al formulari de la pestanya «Documents» de «Medi ambient»
    expect(page.get_by_role("heading", name="Puja un document de recerca")).to_be_visible()
    entry = page.locator("#barra-lateral").get_by_role("link", name="Medi ambient", exact=True)
    expect(entry).to_have_attribute("aria-current", "page")
    review("menu-documents-recerca")


def test_the_board_does_not_see_the_entry(page, live_server, transactional_db):
    board = make_admin("junta.prova", "board")
    login_admin(page, live_server.url, board.login)
    page.goto(f"{live_server.url}{reverse('administration:environment_overview')}")
    sidebar = page.locator("#barra-lateral")
    expect(sidebar.get_by_role("link", name="Medi ambient", exact=True)).to_have_count(1)
    expect(sidebar.get_by_role("link", name="Documents de recerca")).to_have_count(0)
