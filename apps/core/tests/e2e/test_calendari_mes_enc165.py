"""ENC-165 (c) (§6.45): a l'escriptori, quatre setmanes en graella; al mòbil, una agenda sense dies
buits. Arrossegar i el botó obren el mateix, amb la finestra comuna."""

import re

import pytest
from playwright.sync_api import expect

from .conftest import settle
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def test_the_month_and_moving_a_date(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/calendari-mes/")
    expect(page.get_by_role("heading", name="Del 5 d'abril")).to_be_visible()
    review("calendari-mes")

    days = page.locator(".cartelera-dia")
    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    assert len({round(days.nth(i).bounding_box()["y"]) for i in range(7)}) == 1
    cards = page.locator(".cartelera .horario-acte")
    assert all(
        cards.nth(i).evaluate("c => c.scrollWidth <= c.clientWidth") for i in range(cards.count())
    )

    dialog = page.get_by_role("dialog")
    with page.expect_request("**/moure-activitat/?data=2027-04-22"):
        cards.filter(has_text="Sortida a Tossa").drag_to(page.locator('[data-dia="2027-04-22"]'))
    expect(dialog.get_by_role("heading", name="Canvia la data")).to_be_visible()
    expect(dialog.get_by_label("Motiu")).to_be_visible()
    with page.expect_request("**/moure-activitat/?data=2027-04-23"):
        dialog.get_by_label("Nova data").fill("2027-04-23")
        dialog.get_by_role("button", name="Mira què passarà").click()
    # La mostra respon sempre el mateix dia: així se sap que el tros ja s'ha canviat.
    expect(dialog.get_by_label("Nova data")).to_have_value("2027-04-22")
    expect(dialog.get_by_role("button", name="Canvia la data")).to_be_disabled()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()

    page.get_by_role("link", name=re.compile("Canvia de data.*Tossa")).press("Enter")
    expect(dialog.get_by_role("heading", name="Canvia la data")).to_be_visible()
    review("calendari-mes-moure")
    page.keyboard.press("Escape")

    page.set_viewport_size({"width": 390, "height": 844})
    settle(page)
    expect(page.locator('[data-dia="2027-04-07"]')).to_be_hidden()
