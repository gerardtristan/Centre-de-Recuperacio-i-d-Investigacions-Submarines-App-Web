"""Prosa amb paraules llargues (T-DX-243; auditoria T-DX-220, P2; proposta de la REVISIÓ): una
adreça o una paraula sense espais dins d'un bloc de text de la web pública es parteix i no fa
desbordar la pàgina a 320 px. Només dades inventades."""

import pytest
from playwright.sync_api import expect

from apps.website import pages

from .conftest import make_admin

pytestmark = pytest.mark.e2e

LONG = "https://www.exemple-inventat.cat/una-adreca-molt-llarga-sense-cap-espai-per-partir-la-linia"
TITLE = "Immersionsdekompressionsstopptabellenverzeichnis"  # una paraula inventada, sense espais


def test_a_long_address_in_a_text_block_does_not_overflow(page, live_server, review):
    editor = make_admin("editor.prova", "administrator")
    blocks = [
        {"kind": "text", "title": TITLE, "body": f"Escriu-nos o mira {LONG} per saber-ne més."}
    ]
    web = pages.save_page(None, actor=editor, slug="prosa-llarga", title="Prosa llarga")[0]
    pages.publish_page(web, blocks, editor, "Primera")
    page.goto(f"{live_server.url}/prosa-llarga/")
    expect(page.get_by_text(LONG, exact=False)).to_be_visible()
    review("prosa-llarga")  # a 320 px, falla si la pàgina desborda
    page.set_viewport_size({"width": 320, "height": 800})
    assert page.evaluate("document.documentElement.scrollWidth") <= 320
