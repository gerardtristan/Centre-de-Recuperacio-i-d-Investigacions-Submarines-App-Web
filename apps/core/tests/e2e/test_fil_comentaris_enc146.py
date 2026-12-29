"""ENC-146 (§6.46): el fil a 1280 i 390 px; retirar obre la finestra comuna amb el teclat."""

import re

import pytest
from playwright.sync_api import expect

from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def test_the_thread_and_the_withdrawal(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/comentaris/")
    expect(page.get_by_role("link", name="transsecte.pdf")).to_be_visible()
    review("comentaris")

    # El botó és el camp de fitxer de debò: rep el teclat i diu els noms triats.
    field = page.get_by_label("Adjunta fitxers")
    page.get_by_label("Escriu un comentari").focus()
    page.keyboard.press("Tab")
    expect(field).to_be_focused()
    field.set_input_files(
        [
            {"name": "a.pdf", "mimeType": "application/pdf", "buffer": b"%PDF"},
            {"name": "b.txt", "mimeType": "text/plain", "buffer": b"b"},
        ]
    )
    expect(page.locator(".fil-triats")).to_have_text("a.pdf b.txt")
    review("comentaris-triats")

    page.locator(".fil summary").press("Enter")
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_label("Motiu")).to_be_visible()
    # Amb una acció destructiva, el focus no va al camp sinó a «Deixa'l» (§6.39).
    expect(dialog.get_by_role("button", name="Deixa'l")).to_be_focused()
    # ENC-146: al costat de l'acció, mai ample i a sota.
    page.set_viewport_size({"width": 1280, "height": 900})
    # Tots dos a la mateixa mesura: mentre la finestra s'obre, es mouen.
    stay, go = dialog.get_by_role("button", name=re.compile("^(Deixa'l|Retira'l)$")).evaluate_all(
        "buttons => buttons.map(b => b.getBoundingClientRect().toJSON())"
    )
    assert abs(stay["y"] - go["y"]) < 1
    assert stay["width"] < 200
    review("comentaris-retirar")
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
