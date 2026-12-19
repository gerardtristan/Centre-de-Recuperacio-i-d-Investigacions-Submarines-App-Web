"""T-DX-314 (document del propietari, p. 4): l'inici de l'administració porta les entrades com a
botons i l'aparença és al peu de la barra lateral, a totes les pàgines. Només dades inventades."""

import pytest
from django.conf import settings as django_settings
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin

pytestmark = pytest.mark.e2e

BUTTON_LOOK = """e => {
    const s = getComputedStyle(e);
    return s.backgroundColor !== 'rgba(0, 0, 0, 0)' || parseFloat(s.borderTopWidth) > 0;
}"""


def _home(page, live_server, texts):
    login_admin(page, live_server.url, texts.login)
    page.goto(f"{live_server.url}/{django_settings.ADMIN_URL_PATH}/")


def test_the_entries_of_the_home_are_buttons(page, live_server, texts, review):
    page.set_viewport_size({"width": 1280, "height": 900})
    _home(page, live_server, texts)
    entries = page.locator(".inici-admin-botons a.boto")
    assert entries.count() > 5
    assert entries.first.evaluate(BUTTON_LOOK)
    # L'aparença ja no és una targeta al final de l'inici.
    expect(page.locator("main").get_by_role("heading", name="Aparença")).to_have_count(0)
    review("inici-admin-botons")


def test_the_theme_is_chosen_from_the_sidebar_footer(page, live_server, texts, review):
    page.set_viewport_size({"width": 1280, "height": 900})
    _home(page, live_server, texts)
    summary = page.locator(".lateral-aparenca summary")
    expect(summary).to_be_visible()
    summary.click()
    page.locator(".lateral-aparenca label").filter(has_text="Fosc").click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    review("aparenca-lateral")
    # També a una altra pàgina: és al peu de la barra, no a l'inici.
    page.goto(f"{live_server.url}{reverse('administration:members_list')}")
    expect(page.locator(".lateral-aparenca summary")).to_be_visible()


def test_the_footer_of_the_drawer_has_the_theme_on_mobile(page, live_server, texts, review):
    page.set_viewport_size({"width": 390, "height": 900})
    _home(page, live_server, texts)
    page.locator(".boto-menu").click()
    expect(page.locator(".lateral-aparenca summary")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    review("aparenca-lateral-mobil")
