"""T-DX-319 (revisió del 18/12/2026): l'entrada d'administració, sense el menú ni el peu de la web
pública. La part de servidor és a `apps/accounts/tests/test_entrada_admin_dx319.py`; aquí, la
pantalla a 1280 i 390 px. Només dades inventades."""

import pytest
from django.conf import settings
from playwright.sync_api import expect

from .conftest import login_admin  # noqa: F401 (assegura el mòdul de suport)

pytestmark = pytest.mark.e2e


def test_the_admin_entrance_is_only_the_form(page, live_server, texts, review):
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(f"{live_server.url}/{settings.ADMIN_URL_PATH}/entrar/")
    expect(page.get_by_role("heading", level=1, name="Entrada d'administració")).to_be_visible()
    expect(page.get_by_role("navigation", name="Navegació principal")).to_have_count(0)
    expect(page.locator("footer.peu-public")).to_have_count(0)
    review("entrada-admin-neta")
