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

    # P-1421 C: el resum s'omple mentre es tria, sense tocar cap import.
    summary = page.locator("[data-resum-tria]")
    total = page.locator(".es-total dd").inner_text()
    expect(summary.locator("div").first).to_have_text("NeoprèEl porta · talla M")
    expect(summary).to_contain_text("LlanternaEn vol")
    page.get_by_label("Llanterna en vull").uncheck()
    expect(summary).not_to_contain_text("Llanterna")
    page.get_by_label("Talla: Jaquet").fill("<b>L</b>")
    expect(summary).to_contain_text("JaquetEl necessita · talla <b>L</b>")  # text, mai HTML
    page.get_by_label("Guants en vull").check()
    entered = summary.locator(".es-nova")
    expect(entered).to_have_text("GuantsEn vol")
    motion = "e => getComputedStyle(e).animationDuration"
    assert float(entered.evaluate(motion).rstrip("s")) <= 0.6
    page.emulate_media(reduced_motion="reduce")
    assert float(entered.evaluate(motion).rstrip("s")) < 0.01
    page.emulate_media(reduced_motion="no-preference")
    assert page.locator(".es-total dd").inner_text() == total

    steps = page.locator(".tramite-columnes .tramite-pas")
    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    assert len({round(steps.nth(i).bounding_box()["y"]) for i in range(4)}) == 1
    main, side = (page.locator(".inscripcio-cols > .targeta").nth(i) for i in (0, 1))
    assert side.bounding_box()["x"] > main.bounding_box()["x"]
    page.set_viewport_size({"width": 390, "height": 844})
    settle(page)
    assert side.bounding_box()["y"] > main.bounding_box()["y"]
