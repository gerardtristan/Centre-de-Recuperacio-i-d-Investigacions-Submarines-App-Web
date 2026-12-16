"""T-DX-256 (auditoria T-DX-220, P2, fila «reassignar»): a 1280 px la taula ocupa dos terços i
el tauler un terç, l'hora no es parteix i no hi ha fons al voltant. Dades inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_reassign_uses_two_thirds_and_keeps_the_hour_whole(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/en-construccio/reassignar/")
    expect(page.locator(".reasigna")).to_have_css("background-color", "rgba(0, 0, 0, 0)")
    main = page.locator("main").evaluate("m => m.clientWidth")
    table = page.locator(".reasigna-agenda").evaluate("e => e.getBoundingClientRect().width")
    assert table > main * 0.55
    hour = page.locator(".reasigna-agenda tbody td:first-child .codi").first
    assert hour.evaluate("e => e.getClientRects().length") == 1  # una sola línia
    review("reassignar")
