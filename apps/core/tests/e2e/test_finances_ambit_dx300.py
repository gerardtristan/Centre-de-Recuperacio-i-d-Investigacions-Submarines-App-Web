"""T-DX-300 (auditoria T-DX-220, P2, fila «finances-ambit»): la taula, que és la resposta, va
primer i a tota l'amplada; el botó, a la capçalera, i l'anell, plegat a sota. Dades inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_table_comes_first_at_full_width_and_the_ring_is_optional(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/en-construccio/finances-ambit/")
    header = page.locator(".capcalera-pagina")
    expect(header.get_by_role("button", name="Registra una despesa")).to_be_attached()
    region = page.get_by_role("region", name="Resultat per àmbit")
    main = page.locator("main").evaluate("m => m.clientWidth")
    assert region.evaluate("e => e.getBoundingClientRect().width") > main * 0.8
    ring = page.locator("details.gastos-detall")
    expect(ring).not_to_have_attribute("open", "")
    assert region.evaluate("e => e.getBoundingClientRect().top") < ring.evaluate(
        "e => e.getBoundingClientRect().top"
    )
    label = page.locator(".en-construccio").first.bounding_box()
    button = header.get_by_role("button", name="Registra una despesa").bounding_box()
    assert label["y"] + label["height"] <= button["y"]  # l'etiqueta no tapa el botó
    review("finances-ambit")
