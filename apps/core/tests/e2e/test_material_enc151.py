"""ENC-151 (§6.50): costos i preus, i l'avís de preu nou, a 1280 i 390 px."""

import re

import pytest
from playwright.sync_api import expect

from .conftest import settle
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def test_costs_prices_and_the_new_price(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/material-costos/")
    losing = page.get_by_role("row", name="Regulador")
    expect(losing).to_contain_text("El club hi perd 2,00 € per unitat")
    price = losing.get_by_role("textbox", name="Preu per unitat en euros")
    expect(price).to_have_accessible_description(re.compile("El club hi perd 2,00"))
    expect(page.get_by_role("button", name="Desa igualment")).to_be_visible()
    review("material-costos")

    for width in (390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        settle(page)
        assert page.evaluate("document.documentElement.scrollWidth") <= width
