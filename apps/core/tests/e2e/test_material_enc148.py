"""ENC-148 (§6.49): la llista de material a 1280 i 390 px."""

import pytest
from playwright.sync_api import expect

from .conftest import settle
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def test_the_list(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/material-llista/")
    inherited = page.get_by_role("row", name="Neoprè")
    expect(inherited.get_by_role("link", name="Busseig")).to_be_visible()
    expect(inherited.get_by_role("button")).to_have_count(0)  # decisió 138: no es pot treure
    review("material-llista")

    nav, card = (page.locator(".llista-material-cols > .targeta").nth(i) for i in (0, 1))
    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    assert card.bounding_box()["x"] > nav.bounding_box()["x"] + nav.bounding_box()["width"] - 1
    for width in (390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        settle(page)
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert card.bounding_box()["y"] > nav.bounding_box()["y"]
