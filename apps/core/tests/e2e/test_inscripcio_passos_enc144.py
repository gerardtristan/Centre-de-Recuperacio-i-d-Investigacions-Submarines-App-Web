"""ENC-144 (§6.47): els passos a 1280 i 390 px; la tria del material amb el teclat."""

import pytest
from playwright.sync_api import expect

from .conftest import settle
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def test_the_steps_and_the_material(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/inscripcio-passos/")
    expect(page.locator(".tramite-columnes [aria-current=step]")).to_contain_text("Material")
    review("inscripcio-passos")

    wetsuit = page.get_by_role("group", name="Neoprè")
    wetsuit.get_by_role("radio", name="El necessito").focus()
    page.keyboard.press("ArrowLeft")
    expect(wetsuit.get_by_role("radio", name="El porto")).to_be_checked()

    steps = page.locator(".tramite-columnes .tramite-pas")
    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    assert len({round(steps.nth(i).bounding_box()["y"]) for i in range(4)}) == 1
    main, side = (page.locator(".inscripcio-cols > .targeta").nth(i) for i in (0, 1))
    assert side.bounding_box()["x"] > main.bounding_box()["x"]
    page.set_viewport_size({"width": 390, "height": 844})
    settle(page)
    assert side.bounding_box()["y"] > main.bounding_box()["y"]
