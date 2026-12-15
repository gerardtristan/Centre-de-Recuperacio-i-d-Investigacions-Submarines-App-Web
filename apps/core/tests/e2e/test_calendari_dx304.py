"""T-DX-304 (auditoria T-DX-220, P2, fila «calendari»): a 1280 px, la mateixa agenda per dies que
al mòbil, en columnes, sense la graella d'hores gairebé buida ni blocs que es tapen. Dades
inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_week_is_a_day_agenda_on_desktop_too(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    page.goto(f"{live_server.url}/en-construccio/calendari/")
    expect(page.locator(".horario-hores, .horario-tope")).to_have_count(0)
    clashes = page.locator(".horario-acte.es-xoc")
    expect(clashes).to_have_count(2)
    first, second = (clashes.nth(i).bounding_box() for i in range(2))
    assert first["y"] + first["height"] <= second["y"]  # una sota l'altra, no a sobre
    expect(clashes.first.locator(".xip")).to_be_visible()  # el tipus, també a l'escriptori
    review("calendari")
