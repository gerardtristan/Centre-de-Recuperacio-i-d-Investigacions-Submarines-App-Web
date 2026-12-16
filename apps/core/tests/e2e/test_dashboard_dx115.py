"""Revisió del dashboard amb Parrilla (T-DX-115, B, C i D): al mòbil es veuen totes les pestanyes
(T-DX-241: es parteixen en files), i a 1280 px una targeta amb gràfics ocupa tota la fila (abans, en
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


@pytest.mark.parametrize("width", [320, 390])
def test_every_panel_tab_is_on_screen_on_a_phone(page, live_server, transactional_db, width):
    """T-DX-241 (auditoria, P2 «Dashboard»): les pestanyes es parteixen en files; cap no queda
    fora de la pantalla ni amagada en una tira que es desplaça sense barra."""
    page.set_viewport_size({"width": width, "height": 800})
    _members_panel(page, live_server)
    strip = page.locator("nav.pestanyes")
    s = strip.bounding_box()
    tabs = strip.locator("a.pestanya")
    assert tabs.count() >= 5
    for i in range(tabs.count()):
        t = tabs.nth(i).bounding_box()
        assert s["x"] - 1 <= t["x"] and t["x"] + t["width"] <= s["x"] + s["width"] + 1, i
        assert t["height"] >= 44
    assert strip.evaluate("e => e.scrollWidth <= e.clientWidth")
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_dashboard_tabs_review(page, live_server, transactional_db, review):
    """T-DX-241: les captures de la tira de pestanyes a 1280, 390 i 320 px."""
    _members_panel(page, live_server)
    review("pestanyes-socis")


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
