"""T-DX-250 (auditoria T-DX-220, P2, fila «/gestio/permisos/»): la matriu de permisos a tota
l'amplada, sense la targeta al voltant de la pàgina i amb la capçalera i els filtres comuns. Al
mòbil, una graella que es desplaça de costat amb el permís fix, en lloc de la taula apilada de
8.700 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin

pytestmark = pytest.mark.e2e


def test_the_matrix_uses_the_whole_width_and_stays_a_grid(page, live_server, texts, review):
    login_admin(page, live_server.url, texts.login)
    page.goto(f"{live_server.url}{reverse('administration:permission_matrix')}")
    expect(page.locator(".capcalera-pagina h1")).to_have_text("Rols i permisos")
    expect(page.locator(".avisador")).to_have_css("background-color", "rgba(0, 0, 0, 0)")
    expect(page.locator("form.barra-filtres")).to_have_count(1)
    module_top = page.get_by_label("Mòdul").evaluate("e => e.getBoundingClientRect().top")
    assert (
        abs(
            module_top
            - page.get_by_label("Rol", exact=True).evaluate("e => e.getBoundingClientRect().top")
        )
        < 2
    )
    region = page.get_by_role("region", name="Matriu de permisos")
    main_width = page.locator("main").evaluate("m => m.clientWidth")
    # abans, el formulari de `formulari` la tancava en 40rem (uns 640 px)
    assert region.evaluate("r => r.clientWidth") > 0.8 * main_width
    review("matriu")

    page.set_viewport_size({"width": 390, "height": 900})
    table = region.get_by_role("table")
    expect(table).to_have_css("display", "table")
    expect(table.locator("thead")).to_have_css("display", "table-header-group")
    expect(table.locator(".cel-nom").first).to_have_css("position", "sticky")
    height = page.evaluate("document.documentElement.scrollHeight")
    assert height < 4000, height  # apilada, una fila per rol i permís, feia 8.700 px
    # la pàgina no es desplaça de costat: només la regió de la matriu
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
