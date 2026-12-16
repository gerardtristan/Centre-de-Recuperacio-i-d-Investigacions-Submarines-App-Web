"""T-DX-257 (auditoria T-DX-220, P2, fila «fotos»): és feina de gestió, amb la capçalera
«Administració», i el detall de la foto és plegable i comença tancat. Dades inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_photos_are_an_admin_screen_with_a_folded_detail(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/en-construccio/fotos/")
    expect(page.locator(".titol-zona", has_text="Administració")).to_have_count(1)
    detail = page.locator("details.fototeca-detall")
    expect(detail).not_to_have_attribute("open", "")
    expect(detail.get_by_label("Nom")).to_be_hidden()
    review("fotos")
    detail.locator("summary").click()
    expect(detail.get_by_label("Nom")).to_be_visible()
