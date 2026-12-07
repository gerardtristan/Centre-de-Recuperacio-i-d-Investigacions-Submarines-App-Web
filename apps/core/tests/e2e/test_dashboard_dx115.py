"""Revisió del dashboard amb Parrilla (T-DX-115, B, C i D): a 320 px la pestanya del panell actual
es veu sense desplaçar la tira, i a 1280 px una targeta amb gràfics ocupa tota la fila (abans, en
una columna de tres, partia les etiquetes i estirava les altres targetes). Dades inventades."""

import pytest
from django.core.cache import cache
from django.urls import reverse

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def _members_panel(page, live_server):
    cache.clear()
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    page.goto(f"{live_server.url}{reverse('administration:dashboard_panel', args=['members'])}")


def test_the_current_panel_tab_is_on_screen_at_320(page, live_server, transactional_db):
    page.set_viewport_size({"width": 320, "height": 800})
    _members_panel(page, live_server)
    strip = page.locator("nav.pestanyes")
    current = strip.locator('[aria-current="page"]')
    page.wait_for_load_state("load")
    s, c = strip.bounding_box(), current.bounding_box()
    assert s["x"] - 1 <= c["x"] and c["x"] + c["width"] <= s["x"] + s["width"] + 1
    assert page.evaluate("window.scrollY") == 0  # només es mou la tira, no la pàgina


def test_a_card_with_charts_takes_the_whole_row_at_1280(page, live_server, transactional_db):
    page.set_viewport_size({"width": 1280, "height": 900})
    _members_panel(page, live_server)
    grid = page.locator(".graella-targetes").bounding_box()
    card = page.locator(".targeta", has=page.locator("figure.grafic-barres")).first
    box = card.bounding_box()
    assert abs(box["width"] - grid["width"]) < 2
    # El total, a la dreta amb les xifres, també en una targeta ampla (T-DX-201: sortia al mig)
    total = card.locator(".grafic-total").first.bounding_box()
    value = card.locator(".grafic-valor").first.bounding_box()
    assert abs((total["x"] + total["width"]) - (value["x"] + value["width"])) < 2


def test_the_chart_table_total_is_aligned_at_320(page, live_server, transactional_db):
    """T-DX-201 (abans a la pantalla en construcció «Gràfics», retirada a la T-DX-202): a 320 px,
    amb la taula del gràfic oberta, la fila del total s'apila com les altres i «Total» va a
    l'esquerra, com el nom de cada fila."""
    page.set_viewport_size({"width": 320, "height": 800})
    _members_panel(page, live_server)
    figure = page.get_by_role("figure", name="Altes", exact=True)
    figure.locator("summary", has_text="Veure-ho en una taula").click()
    row = figure.locator("tbody td").first.bounding_box()
    total = figure.locator("tfoot td").bounding_box()
    assert abs((total["x"] + total["width"]) - (row["x"] + row["width"])) < 2
    align = figure.locator("tfoot th").evaluate("e => getComputedStyle(e).textAlign")
    assert align in ("left", "start")


def test_the_chart_table_figures_are_right_aligned_at_1280(page, live_server, transactional_db):
    """T-DX-204: a la taula del gràfic, la columna «Xifra» (capçalera, files i total) va a la
    dreta, com qualsevol columna de xifres de la `taula` (`cel-import`, T-M04-15)."""
    page.set_viewport_size({"width": 1280, "height": 900})
    _members_panel(page, live_server)
    figure = page.get_by_role("figure", name="Altes", exact=True)
    figure.locator("summary", has_text="Veure-ho en una taula").click()
    for cell in ("thead th:last-child", "tbody td", "tfoot td"):
        align = figure.locator(cell).first.evaluate("e => getComputedStyle(e).textAlign")
        assert align in ("right", "end"), cell
