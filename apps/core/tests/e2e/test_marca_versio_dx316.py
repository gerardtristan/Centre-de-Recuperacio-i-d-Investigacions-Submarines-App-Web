"""T-DX-316 (respostes del propietari, 18/12/2026): la marca de versió es veu al peu, a l'entrada i
a l'administració, i no tapa ni trenca res. Només dades inventades."""

import pytest
from django.conf import settings as django_settings
from playwright.sync_api import expect

from .conftest import login_admin

pytestmark = pytest.mark.e2e


@pytest.fixture(autouse=True)
def stamp(settings):
    settings.SHOW_VERSION_STAMP = True
    settings.APP_COMMIT = "a1b2c3d"
    settings.APP_BUILT_AT = "18/12/2026"


def _is_below_the_content(page):
    return page.evaluate(
        """() => {
            const stamp = document.querySelector('.marca-versio').getBoundingClientRect();
            const main = document.querySelector('main').getBoundingClientRect();
            return stamp.top >= main.bottom - 1 && stamp.left >= 0 && stamp.right <= innerWidth;
        }"""
    )


def test_the_stamp_is_at_the_foot_of_the_sign_in_page(page, live_server, review):
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(f"{live_server.url}/{django_settings.ADMIN_URL_PATH}/entrar/")
    stamp = page.locator(".marca-versio")
    expect(stamp).to_have_text("Versió a1b2c3d · 18/12/2026")
    assert _is_below_the_content(page)
    review("marca-versio-entrada")


def test_the_stamp_spans_the_page_next_to_the_admin_sidebar(page, live_server, texts, review):
    page.set_viewport_size({"width": 1280, "height": 900})
    login_admin(page, live_server.url, texts.login)
    page.goto(f"{live_server.url}/{django_settings.ADMIN_URL_PATH}/")
    expect(page.locator(".marca-versio")).to_be_visible()
    assert _is_below_the_content(page)
    # Ocupa tota l'amplada de la quadrícula, no la columna estreta del menú lateral.
    box = page.locator(".marca-versio").bounding_box()
    assert box["width"] > 600
    review("marca-versio-admin")
