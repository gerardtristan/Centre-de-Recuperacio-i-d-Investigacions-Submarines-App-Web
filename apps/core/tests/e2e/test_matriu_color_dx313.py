"""T-DX-313 (document del propietari, p. 12): a /gestio/permisos/ una cel·la amb «Sí» es
distingeix d'una de buida pel color i per una marca (✓), i el color segueix el valor triat
abans de desar. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin

pytestmark = pytest.mark.e2e


def _mark(cell):
    return cell.locator(".permis-marca").evaluate("m => getComputedStyle(m, '::before').content")


def _background(cell):
    return cell.evaluate("c => getComputedStyle(c).backgroundColor")


def test_a_yes_cell_has_colour_and_a_mark(page, live_server, texts, review):
    page.set_viewport_size({"width": 1280, "height": 900})
    login_admin(page, live_server.url, texts.login)
    page.goto(f"{live_server.url}{reverse('administration:permission_matrix')}")
    yes = page.locator("td:has(option[value='all']:checked)").first
    none = page.locator("td:has(option[value='']:checked)").first
    # El localitzador es tornaria a resoldre en canviar el valor: se li dona un id estable.
    none.evaluate("c => { c.id = 'cel-buida'; }")
    none = page.locator("#cel-buida")
    expect(yes.locator(".permis-marca")).to_be_visible()
    assert "✓" in _mark(yes) and "—" in _mark(none)
    assert _background(yes) != _background(none)
    # El text de la cel·la diu el mateix que el color: el desplegable continua dient «Sí».
    expect(yes.locator("select option:checked")).to_have_text("Sí")
    review("matriu-si-color")

    # El color segueix el valor triat, abans de desar.
    selector = none.locator("select")
    selector.select_option("all")
    assert "✓" in _mark(none) and _background(none) == _background(yes)
    selector.select_option("")
    assert "—" in _mark(none)


def test_the_legend_is_read_on_mobile(page, live_server, texts, review):
    page.set_viewport_size({"width": 390, "height": 900})
    login_admin(page, live_server.url, texts.login)
    page.goto(f"{live_server.url}{reverse('administration:permission_matrix')}")
    legend = page.locator(".avisador-llegenda")
    expect(legend).to_contain_text("Sí")
    expect(legend).to_contain_text("Parcial")
    box = legend.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 391
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    review("matriu-si-color-mobil")
