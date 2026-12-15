"""T-DX-255 (auditoria T-DX-220, P2, fila «xats»): la llista de converses a la superfície estàndard,
la drecera J/K només on hi ha teclat i el comptador igual als missatges nous. Dades inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_chat_list_is_light_counter_matches_and_no_shortcut_on_mobile(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    page.goto(f"{live_server.url}/en-construccio/xats/")
    body_bg = page.locator("body").evaluate("b => getComputedStyle(b).backgroundColor")
    expect(page.locator(".teletipo-lateral")).to_have_css("background-color", body_bg)
    current = page.locator(".teletipo-fila[aria-current]")
    expect(current.locator(".teletipo-compte")).to_contain_text("2")
    expect(page.locator(".teletipo-punt")).to_have_count(2)
    expect(page.locator(".teletipo-drecera")).to_be_visible()
    review("xats")

    page.set_viewport_size({"width": 390, "height": 900})
    expect(page.locator(".teletipo-drecera")).to_be_hidden()
