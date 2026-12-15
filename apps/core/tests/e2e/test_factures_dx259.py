"""T-DX-259 (auditoria T-DX-220, P2, fila «factures»): amb la facturació desactivada no hi ha cap
formulari actiu, i la factura d'exemple és a la superfície estàndard, no en blanc. Dades
inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_disabled_invoicing_shows_no_form_and_a_standard_sheet(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/en-construccio/factures/")
    expect(page.get_by_text("La facturació està desactivada")).to_be_visible()
    expect(page.locator(".emisor form")).to_have_count(0)
    expect(page.get_by_role("button", name="Demana la factura")).to_have_count(0)
    sheet = page.get_by_role("article", name="Com serà una factura")
    expect(sheet).not_to_have_css("background-color", "rgb(244, 245, 242)")  # --paper
    review("factures")
