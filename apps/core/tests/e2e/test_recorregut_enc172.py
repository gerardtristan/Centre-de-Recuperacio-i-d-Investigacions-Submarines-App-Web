"""ENC-172 (§6.42): «Com va». A l'escriptori, el recorregut a l'esquerra i l'acció a la dreta; al
mòbil, l'acció a dalt."""

import pytest
from playwright.sync_api import expect

from .conftest import settle
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def test_the_journey_is_laid_out_and_read(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/recorregut/")
    course = page.locator(".recorregut").first
    action = page.locator(".recorregut-accio").first
    expect(course.locator("[aria-current=step]")).to_contain_text("Etapa 3 de 6, ara")
    review("recorregut")

    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    assert action.bounding_box()["x"] > course.bounding_box()["x"]
    next_class = page.get_by_role("region", name="La pròxima classe")
    gap = next_class.bounding_box()["y"] - (
        action.bounding_box()["y"] + action.bounding_box()["height"]
    )
    assert gap < 40  # la targeta de sota no es separa per l'alçada del recorregut

    page.set_viewport_size({"width": 390, "height": 844})
    settle(page)
    assert action.bounding_box()["y"] < course.bounding_box()["y"]
