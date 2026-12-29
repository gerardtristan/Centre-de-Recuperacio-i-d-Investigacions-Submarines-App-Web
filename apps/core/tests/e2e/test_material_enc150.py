"""ENC-150 (§6.48): la graella de material a 1280 i 390 px."""

import pytest
from playwright.sync_api import expect

from .conftest import settle
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def test_the_grid(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/material-graella/")
    row = page.get_by_role("row", name="Emma Batalla Vives")
    expect(row).to_contain_text("Per assignar")
    review("material-graella")

    cells = row.locator("td")
    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    assert len({round(cells.nth(i).bounding_box()["y"]) for i in range(cells.count())}) == 1
    # amb els botons, les cinc columnes continuen cabent sense desplaçar la graella
    grid = page.locator(".graella-material")
    assert grid.evaluate("g => g.scrollWidth <= g.clientWidth")
    for width in (390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        settle(page)
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        tops = {round(cells.nth(i).bounding_box()["y"]) for i in range(cells.count())}
        assert len(tops) == cells.count()  # una targeta: cada tipus, una línia
