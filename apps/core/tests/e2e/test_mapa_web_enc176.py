"""ENC-176: el mapa de la web en taules, i l'avís en retirar una pàgina enllaçada. El dibuix, a
DISSENY. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.website import pages

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def to(url, label):
    return {"kind": "button", "label": label, "target": url}


@pytest.fixture
def web(transactional_db):
    """Tres pàgines publicades: l'«origen» porta a «desti» i a una adreça que no hi és."""
    president = make_admin("presidencia.prova", "president")
    made = {}
    for slug in ("desti", "altra", "origen"):
        title = f"Pàgina inventada {slug}"
        made[slug] = pages.save_page(None, actor=president, slug=slug, title=title)[0]
    blocks = [to("/desti/", "Cap al destí"), to("/no-hi-es/", "Cap enlloc")]
    pages.save_draft(made["origen"], blocks, president)
    for page in made.values():
        pages.publish_draft(page, president)
    return president, made


def test_the_map_in_tables_and_the_warning_before_retiring(page, live_server, web, review):
    president, made = web
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    page.get_by_role("link", name="Mapa de pàgines").click()
    expect(page.get_by_role("heading", name="Mapa de pàgines")).to_be_visible()
    broken = page.locator('tr[data-estat="missing"]', has_text="Cap enlloc")
    expect(broken).to_contain_text("Enllaç trencat")
    alone = page.locator("tr[data-sola]", has_text="Pàgina inventada altra")
    expect(alone).to_contain_text("Ningú no hi arriba")
    review("mapa-web")

    versions = reverse("administration:website_page_versions", args=[made["desti"].pk])
    page.goto(f"{live_server.url}{versions}")
    expect(page.get_by_text("Si la retires, aquests enllaços")).to_be_visible()
    review("retirar-pagina-enllacada")
    page.get_by_role("button", name="Retira la pàgina").click()
    expect(page.get_by_text("Hi portaven aquests enllaços")).to_contain_text("Cap al destí")
