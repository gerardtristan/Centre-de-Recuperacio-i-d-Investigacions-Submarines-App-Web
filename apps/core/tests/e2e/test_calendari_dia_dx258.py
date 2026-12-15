"""T-DX-258 (auditoria T-DX-220, P2, fila «calendari-dia»): el títol diu què passa aquest dia i, al
mòbil, el nom de cada activitat va sota la seva barra en lloc de quedar tallat. Dades inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_day_title_is_specific_and_labels_go_below_on_mobile(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/en-construccio/calendari-dia/")
    expect(page.get_by_role("heading", level=1)).to_have_text(
        "Dimecres 14/04: 2 activitats no hi caben"
    )
    expect(page.locator(".asueto-barra-t").first).to_be_visible()
    expect(page.locator(".asueto-etiqueta").first).to_be_hidden()
    review("calendari-dia")

    page.set_viewport_size({"width": 390, "height": 900})
    expect(page.locator(".asueto-barra-t").first).to_be_hidden()
    label = page.locator(".asueto-etiqueta").first
    expect(label).to_have_text("Revisió del material · 17:00–18:00")
    assert label.evaluate("e => e.scrollWidth <= e.clientWidth")  # sencer, no tallat
