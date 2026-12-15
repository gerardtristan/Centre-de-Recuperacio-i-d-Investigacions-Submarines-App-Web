"""T-DX-253 (auditoria T-DX-220, P2, fila «signatures»): sense la jerga «Veure el codi»; el botó diu
què fa. El principal ja es veu principal amb el fieldset desactivat (T-DX-248). Dades inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_signature_buttons_say_what_they_do(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/en-construccio/signatures/")
    actions = page.locator(".antefirma-accions")
    expect(actions.get_by_role("button", name="Mostra l'HTML per copiar")).to_be_attached()
    expect(actions).not_to_contain_text("Veure el codi")
    review("signatures")
