"""T-DX-315 (document del propietari, p. 1 i 6): el destí d'un enllaç amb àncora es ressalta amb una
vora d'accent, i el salt al contingut no ressalta tota la pàgina. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

KEY = "activities.default_requirements_mode"


OUTLINE = "e => [getComputedStyle(e).outlineStyle, parseFloat(getComputedStyle(e).outlineWidth)]"


def _outline(page, selector):
    return page.locator(selector).evaluate(OUTLINE)


def test_the_anchor_of_a_notice_is_highlighted(page, live_server, texts, review):
    page.set_viewport_size({"width": 1280, "height": 900})
    login_admin(page, live_server.url, texts.login)
    page.goto(f"{live_server.url}{reverse('administration:payments_list')}#pagaments-a-revisar")
    assert _outline(page, "#pagaments-a-revisar") == ["solid", 3.0]
    # El contingut sencer no és «un element»: el salt al contingut no el ressalta.
    page.goto(f"{live_server.url}{reverse('administration:payments_list')}#contingut")
    assert _outline(page, "#contingut")[0] == "none"
    assert _outline(page, "#pagaments-a-revisar")[0] == "none"
    page.goto(f"{live_server.url}{reverse('administration:payments_list')}#pagaments-a-revisar")
    review("ressaltat-safata")


def test_the_general_setting_link_lands_on_the_highlighted_value(
    page, live_server, transactional_db, review
):
    page.set_viewport_size({"width": 390, "height": 900})
    manager = make_admin("cursos.prova", "courses_manager")
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:catalogue')}")
    page.get_by_role("link", name="Canvia'l").click()
    detail = reverse("administration:setting_detail", args=["activities", KEY])
    expect(page).to_have_url(f"{live_server.url}{detail}#valor")
    assert _outline(page, "#valor") == ["solid", 3.0]
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    review("ressaltat-ajust-mobil")
