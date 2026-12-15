"""T-DX-254 (auditoria T-DX-220, P2, fila «social»): sense la jerga «llavor a l'atzar» i amb
l'avatar triat dit amb text, no només amb la vora. Dades inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_avatar_text_is_plain_and_says_which_one_is_chosen(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    page.goto(f"{live_server.url}/en-construccio/social/")
    avatar = page.get_by_role("region", name="El teu avatar")
    expect(avatar).to_contain_text("Es genera a l'atzar, mai a partir del teu nom.")
    expect(avatar).not_to_contain_text("llavor")
    expect(avatar.get_by_text("Avatar triat: la variant 1.")).to_be_visible()
    review("social")
