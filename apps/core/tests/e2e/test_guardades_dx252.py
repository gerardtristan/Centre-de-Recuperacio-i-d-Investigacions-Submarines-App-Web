"""T-DX-252 (auditoria T-DX-220, P2, fila «guardades»): «Guardada» es marca una sola vegada, amb el
botó, sense la cinta daurada ni el fons de la targeta grisa al voltant. Contingut inventat."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_saved_is_marked_once_without_ribbon_or_halo(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    page.goto(f"{live_server.url}/en-construccio/guardades/")
    expect(page.locator(".marcador-cinta")).to_have_count(0)
    saved = page.locator(".marcador-targeta").filter(has_text="Sortida a les Medes")
    expect(saved.get_by_role("button", name="Guardada")).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".marcador")).to_have_css("background-color", "rgba(0, 0, 0, 0)")
    review("guardades")
