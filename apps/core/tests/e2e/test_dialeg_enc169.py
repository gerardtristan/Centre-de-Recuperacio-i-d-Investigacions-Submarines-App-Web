"""ENC-169 (§6.39): la finestra comuna, amb el mostrari i només amb teclat: l'acció destructiva no
té el focus en obrir, Tab no passa al fons, Esc tanca només la capa de dalt, el focus torna a qui
l'ha obert i a 390 px surt de baix."""

import pytest
from playwright.sync_api import expect

from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e

IN_DIALOG = "!!document.activeElement.closest('dialog') || document.activeElement === document.body"


def test_dialog_layers_and_focus(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.emulate_media(reduced_motion="reduce")
    page.goto(f"{live_server.url}/en-construccio/peces-llistat/")
    opener = page.locator("summary", has_text="Treu el document")
    opener.focus()
    page.keyboard.press("Enter")

    first = page.get_by_role("dialog", name="Vols treure el document?")
    expect(first.get_by_role("button", name="Deixa'l")).to_be_focused()
    for _ in range(5):
        page.keyboard.press("Tab")
        assert page.evaluate(IN_DIALOG)

    first.locator("summary").click()
    second = page.get_by_role("dialog", name="Què hi ha a dins?")
    expect(second).to_be_visible()
    review("dialeg-dues-capes")
    page.keyboard.press("Escape")
    expect(second).to_be_hidden()
    expect(first).to_be_visible()
    page.keyboard.press("Escape")
    expect(first).to_be_hidden()
    expect(opener).to_be_focused()

    page.set_viewport_size({"width": 390, "height": 844})
    opener.click()
    box = first.bounding_box()
    assert box["x"] == 0 and box["width"] == 390 and round(box["y"] + box["height"]) == 844
    review("dialeg-mobil")
    first.get_by_role("button", name="Deixa'l").click()
    expect(first).to_be_hidden()
    expect(page.locator("details", has=opener).get_by_text("Deixa de veure's")).to_be_hidden()
