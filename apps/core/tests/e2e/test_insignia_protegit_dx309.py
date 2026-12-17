"""T-DX-309: a /gestio/permisos/ a 390 px, la insígnia «Protegit: només l'Administrador» d'una fila
protegida es veu dins de la regió de la matriu, al costat del permís fix. Abans, la cel·la que ocupa
totes les columnes dels rols l'alineava al final (com una taula apilada) i quedava fora de la vista.
Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin

pytestmark = pytest.mark.e2e


def test_the_protected_badge_is_visible_on_mobile(page, live_server, texts, review):
    page.set_viewport_size({"width": 390, "height": 900})
    login_admin(page, live_server.url, texts.login)
    page.goto(f"{live_server.url}{reverse('administration:permission_matrix')}")
    region = page.get_by_role("region", name="Matriu de permisos")
    badge = region.locator("tr.es-protegida .estat").first
    expect(badge).to_contain_text("Protegit")
    # Sense desplaçar la matriu de costat: és el que veu qui obre la pantalla.
    assert region.evaluate("r => r.scrollLeft") == 0
    box = badge.bounding_box()
    view = region.bounding_box()
    assert box["x"] >= view["x"] and box["x"] + box["width"] <= view["x"] + view["width"] + 1, (
        box,
        view,
    )
    review("matriu-protegit")
