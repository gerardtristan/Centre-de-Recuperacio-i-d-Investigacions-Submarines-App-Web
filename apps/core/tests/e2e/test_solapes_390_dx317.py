"""T-DX-317 (revisió del 18/12/2026): amb tres pestanyes obertes la pàgina no s'eixampla a 390 px
(el botó «Menú» quedava tallat) i les pestanyes que no hi caben passen al menú «+N». Només dades
inventades."""

import json

import pytest
from django.conf import settings
from playwright.sync_api import expect

from .conftest import login_admin

pytestmark = pytest.mark.e2e


def test_three_tabs_do_not_widen_the_page_at_390(page, live_server, secretary, member, review):
    page.set_viewport_size({"width": 390, "height": 900})
    login_admin(page, live_server.url, secretary.login)
    here = f"/{settings.ADMIN_URL_PATH}/socis/{member.pk}/"
    page.goto(f"{live_server.url}{here}")
    admin = f"/{settings.ADMIN_URL_PATH}/socis"
    tabs = [
        {"url": f"{admin}/altes/9001/", "etiqueta": "Alta pendent 19", "us": 1},
        {"url": f"{admin}/altes/9002/", "etiqueta": "Alta pendent 20", "us": 2},
        {"url": here, "etiqueta": f"Soci {member.member_number}", "us": 3},
    ]
    page.evaluate(
        "t => sessionStorage.setItem('cris-solapes', JSON.stringify({llista: t, torn: 3}))", tabs
    )
    page.reload()
    expect(page.get_by_role("navigation", name="Fitxes obertes")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), json.dumps(
        page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
    )
    menu = page.locator(".boto-menu")
    box = menu.bounding_box()
    assert box["x"] + box["width"] <= 390
    # L'activa es veu sempre; les que no hi caben són al menú «+N», no tallades.
    expect(page.locator(".solapa.es-activa")).to_be_visible()
    review("tres-pestanyes-390")
