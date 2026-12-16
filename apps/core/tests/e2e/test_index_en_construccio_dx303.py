"""T-DX-303 (auditoria T-DX-220, P2, fila «/gestio/en-construccio/»): l'índex des de
l'administració porta la capçalera «Administració» i la capçalera de pàgina comuna, i marca
l'entrada del menú. Dades inventades."""

import pytest
from playwright.sync_api import expect

from apps.core.models import Role, RolePermission
from apps.core.under_construction import PERMISSION

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def test_admin_index_has_the_admin_zone_and_the_common_header(page, live_server, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = False
    RolePermission.objects.create(
        role=Role.objects.get(code=Role.Code.TREASURER), permission_code=PERMISSION, scope="all"
    )
    login_admin(page, live_server.url, make_admin("tresoreria.prova", "treasurer").login)
    menu_entry(page, "Pantalles en construcció").click()
    expect(page.locator(".titol-zona", has_text="Àrea de socis")).to_have_count(0)
    expect(page.locator(".titol-zona", has_text="Administració").first).to_be_attached()
    expect(page.locator(".capcalera-pagina h1")).to_have_text("Pantalles en construcció")
    expect(page.locator("main ul.enllacos").first.get_by_role("link").first).to_be_visible()
    sidebar = page.locator("#barra-lateral")
    expect(sidebar.get_by_role("link", name="Pantalles en construcció")).to_have_attribute(
        "aria-current", "page"
    )
    review("index-en-construccio")
