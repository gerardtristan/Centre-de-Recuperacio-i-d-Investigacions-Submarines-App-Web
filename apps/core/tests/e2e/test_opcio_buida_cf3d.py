"""Opció buida dels desplegables (auditoria de disseny, CF3d): al traspàs, «Tria un compte»; al lloc
nou, el centre habitual diu «Cap». Cap «---------». Pantalles a 1280, 390 i 320 px. Només dades
inventades."""

import pytest
from django.conf import settings
from playwright.sync_api import expect

from apps.equipment.models import DiveCentre

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_els_desplegables_diuen_que_cal_triar(page, live_server, transactional_db, review):
    DiveCentre.objects.create(name="Centre inventat")
    admin = make_admin("opcio.prova", "treasurer", "courses_manager")
    login_admin(page, live_server.url, admin.login)
    base = f"{live_server.url}/{settings.ADMIN_URL_PATH}/"

    page.goto(base + "tresoreria/traspas/")
    expect(page.get_by_label("Des del compte")).to_contain_text("Tria un compte")
    expect(page.locator("main")).not_to_contain_text("---------")
    review("traspas")

    page.goto(base + "activitats/llocs/nou/")
    expect(page.locator("select option:checked").first).to_have_text("Cap")
    expect(page.locator("main")).not_to_contain_text("---------")
    review("lloc-nou")
