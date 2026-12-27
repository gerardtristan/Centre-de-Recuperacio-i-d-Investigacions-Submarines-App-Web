"""ENC-119 (§6.37): les peces del llistat i de la fitxa, amb el mostrari. Només amb teclat, la
columna que ordena es diu amb `aria-sort`, i a 390 px res no surt de la pantalla."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_list_pieces(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/en-construccio/peces-llistat/")

    expect(page.get_by_role("columnheader", name="Nom")).to_have_attribute("aria-sort", "ascending")
    summary = page.locator("summary", has_text="Llicències")
    body = page.get_by_text("Encara no hi ha cap llicència.")
    expect(body).to_be_hidden()
    summary.focus()
    page.keyboard.press("Enter")
    expect(body).to_be_visible()

    # ENC-163: només amb teclat, en sortir del camp l'import agafa el format
    amount = page.locator("#pl-buit")
    amount.press_sequentially("1234,5")
    expect(amount).to_have_value("1234,5")
    page.keyboard.press("Tab")
    expect(amount).to_have_value("1.234,50")
    # dues xifres separades no són un import: es queda tal com s'ha escrit
    for written, shown in (("45 50", "45 50"), ("45€50", "45€50"), ("€ 1 234,5", "1.234,50")):
        amount.fill(written)
        page.keyboard.press("Tab")
        expect(amount).to_have_value(shown)
        amount.focus()
    # enganxat d'un extracte amb espais al davant: cap xifra no es pot perdre pel camí
    amount.fill("")
    page.keyboard.insert_text(" " * 11 + "1234,50")
    page.keyboard.press("Tab")
    expect(amount).to_have_value("1.234,50")
    expect(page.locator("#pl-erroni")).to_have_value("quaranta")

    page.set_viewport_size({"width": 390, "height": 844})
    # la taula apilada deixa a la vista les capçaleres que ordenen
    expect(page.get_by_role("link", name="Alta")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    review("peces-llistat")
