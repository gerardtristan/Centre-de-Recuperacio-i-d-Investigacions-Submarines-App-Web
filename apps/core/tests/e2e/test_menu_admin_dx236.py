"""Menú d'administració (T-DX-236; auditoria T-DX-220, P1-10, CF4b): la pantalla marca l'entrada
des d'on s'obre, «Textos legals» té entrada pròpia i el grup es diu «Configuració». A 1280 i
390 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.helpers import an_outing

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def test_the_menu_marks_where_a_screen_opens_from(page, live_server, transactional_db, review):
    admin = make_admin("admin.menu", "administrator")
    activity = an_outing(admin, title="Sortida inventada del menú")
    login_admin(page, live_server.url, admin.login)
    sidebar = page.locator("#barra-lateral")

    page.goto(
        f"{live_server.url}{reverse('administration:activity_participants', args=[activity.pk])}"
    )
    current = sidebar.locator('[aria-current="page"]')
    expect(current).to_have_text("Cursos i sortides")
    review("menu-participants")

    page.goto(f"{live_server.url}{reverse('administration:settings')}")
    expect(sidebar.locator(".lateral-grup.es-actual summary")).to_have_text("Configuració")
    expect(current).to_have_text("Ajustos")
    main = page.get_by_role("main")
    expect(main.get_by_role("link", name="Textos legals")).to_be_visible()
    expect(main.get_by_role("link", name="Cost d'ús")).to_have_count(0)  # T-DX-322: és a «Material»
    review("menu-ajustos")

    menu_entry(page, "Textos legals").click()
    expect(current).to_have_text("Textos legals")
    review("menu-textos-legals")
