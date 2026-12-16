"""T-DX-310: al menú de «Socis», «Carnets físics» (decisió 119, només amb l'interruptor encès) i
«Importació de titulacions» (AC29 amb edició). Amagar-los no és el control: les vistes tornen a
exigir el permís i, la dels carnets, l'interruptor. Només dades inventades."""

import pytest
from playwright.sync_api import expect

from apps.core import business_settings
from apps.members import settings as values

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def test_the_secretary_reaches_both_screens_from_the_menu(
    page, live_server, transactional_db, review
):
    secretary = make_admin("secretaria.prova", "secretary")
    business_settings.change(
        values.PHYSICAL_CARD_ENABLED, True, make_admin("admin.prova", "administrator")
    )
    login_admin(page, live_server.url, secretary.login)
    menu_entry(page, "Carnets físics").click()
    expect(page.get_by_role("heading", name="Carnets físics per lliurar", level=1)).to_be_visible()
    expect(
        page.locator("#barra-lateral").get_by_role("link", name="Carnets físics")
    ).to_have_attribute("aria-current", "page")
    review("menu-carnets-fisics")
    menu_entry(page, "Importació de titulacions").click()
    expect(page.get_by_role("heading", name="Importació de titulacions de Cluber")).to_be_visible()


def test_with_the_switch_off_the_cards_entry_is_not_offered(page, live_server, transactional_db):
    secretary = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, secretary.login)
    menu_entry(page, "Importació de titulacions")  # obre el grup «Socis»
    sidebar = page.locator("#barra-lateral")
    expect(sidebar.get_by_role("link", name="Carnets físics")).to_have_count(0)
