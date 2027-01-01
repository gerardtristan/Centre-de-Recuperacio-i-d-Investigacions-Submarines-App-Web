"""Prosa amb paraules llargues (T-DX-243; auditoria T-DX-220, P2; proposta de la REVISIÓ): una
adreça o una paraula sense espais dins d'un bloc de text de la web pública es parteix i no fa
desbordar la pàgina a 320 px. I els textos secundaris d'un bloc amb fons de color es llegeixen.
Només dades inventades."""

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


@pytest.mark.parametrize("background", ["marine", "accent"])
def test_secondary_text_reads_on_a_coloured_background(page, live_server, review, background):
    """L'autor d'una cita i el «+» d'un desplegable tenen el color del text del fons, no el gris
    dels peus de foto."""
    editor = make_admin("editor.prova", "administrator")
    disclosure = {"kind": "disclosure", "question": "Com s'hi arriba?", "answer": "Amb el metro."}
    blocks = [
        {"kind": "quote", "text": "Una cita.", "attribution": "Algú", "background": background},
        {"kind": "section", "columns": [[disclosure]], "background": background},
    ]
    web = pages.save_page(None, actor=editor, slug="fons", title="Fons de color")[0]
    pages.publish_page(web, blocks, editor, "Primera")
    page.goto(f"{live_server.url}/fons/")
    review(f"fons-{background}")
    colour = "(el, pseudo) => getComputedStyle(el, pseudo).color"
    text = page.locator(".bloc-quote blockquote").evaluate(colour)
    assert page.locator(".bloc-quote figcaption").evaluate(colour) == text
    assert page.locator(".bloc-disclosure summary").evaluate(colour, "::after") == text
    # Una targeta té fons clar propi: a dins, el text i les dades tornen al color de sempre.
    card, details, normal = page.locator(".bloc-disclosure").evaluate(
        """(el) => {
          el.insertAdjacentHTML("afterend", '<div class="targeta"><p class="bloc-activitat-dades">'
            + 'Dissabte</p></div>');
          document.querySelector("main").insertAdjacentHTML("beforeend",
            '<div class="bloc-fons-soft">Text</div>');
          return [".targeta", ".bloc-activitat-dades", "main > .bloc-fons-soft"].map(
            (one) => getComputedStyle(document.querySelector(one)).color);
        }"""
    )
    assert card == details == normal != text
