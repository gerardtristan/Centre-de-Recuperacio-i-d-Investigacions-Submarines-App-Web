"""T-DX-302 (auditoria T-DX-220, P2, files «avisos-junta» i «novetats»): una sola safata del soci,
amb els avisos de la junta, les novetats amb data i els textos legals, i un sol botó principal.
Dades inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_one_inbox_with_news_and_a_single_main_button(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    page.goto(f"{live_server.url}/en-construccio/avisos-junta/")
    expect(page.get_by_role("heading", level=1)).to_have_text("Avisos i novetats")
    news = page.get_by_role("region", name="Novetats de la plataforma")
    expect(news.locator("details")).to_have_count(2)
    expect(news.locator("summary").first).to_contain_text("12/11/2026")
    expect(page.locator("main .boto-principal")).to_have_count(1)
    review("avisos-i-novetats")  # que «novetats» ja no existeix ho prova test_screens.py
