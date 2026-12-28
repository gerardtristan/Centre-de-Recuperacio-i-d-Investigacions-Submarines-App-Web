"""ENC-165 (a) (§6.43): el calendari de l'administració. A l'escriptori, la setmana en set
columnes; al mòbil, una agenda."""

import pytest
from playwright.sync_api import expect

from .conftest import settle
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def test_the_week_the_clashes_and_the_day(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/calendari-administracio/")
    expect(page.get_by_role("heading", name="1 xoc")).to_be_visible()
    review("calendari-administracio")

    days = page.locator(".horario-dia")
    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    # La setmana és una graella: els set dies en una sola fila, i cap targeta no desborda.
    assert len({round(days.nth(i).bounding_box()["y"]) for i in range(7)}) == 1
    cards = page.locator(".setmana .horario-acte")
    assert all(
        cards.nth(i).evaluate("c => c.scrollWidth <= c.clientWidth") for i in range(cards.count())
    )
    page.set_viewport_size({"width": 390, "height": 844})
    settle(page)
    assert days.nth(1).bounding_box()["y"] > days.nth(0).bounding_box()["y"]
