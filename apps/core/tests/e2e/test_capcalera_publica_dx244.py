"""Capçalera pública (T-DX-244; auditoria T-DX-220, P2 «Web pública»): qui no ha entrat veu «Fes-te
soci» i «Entra». Fins a 1023 px, en una fila pròpia entre el logotip i el menú; a partir de 1024
px, a la dreta. Cap no surt a l'entrada. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

pytestmark = pytest.mark.e2e


def test_a_visitor_finds_join_and_login_in_the_header(page, live_server, texts, review):
    page.goto(f"{live_server.url}{reverse('website:help')}")
    header = page.locator("header.capcalera-compte")
    join = header.get_by_role("link", name="Fes-te soci")
    login = header.get_by_role("link", name="Entra")
    expect(join).to_be_visible()
    expect(login).to_be_visible()
    review("capcalera-publica")
    for width in (1280, 390, 320):
        page.set_viewport_size({"width": width, "height": 800})
        for link in (join, login):
            box = link.bounding_box()
            assert box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= width
    join.click()
    expect(page).to_have_url(f"{live_server.url}{reverse('members:join')}")
    expect(header.get_by_role("link", name="Fes-te soci")).to_have_count(0)
    header.get_by_role("link", name="Entra").click()
    expect(page.locator("header .capcalera-accions")).to_have_count(0)
