"""Responsable d'una sol·licitud d'ajut al navegador (T-M09A-17; P-800, RN-RP-12): el tresorer perd
el rol, la sol·licitud surt a «Sense responsable» i l'administrador hi tria un responsable nou.
Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades."""

import pytest
from django.conf import settings
from playwright.sync_api import expect

from apps.core import roles
from apps.core.models import Department
from apps.grants import services as grants
from apps.grants.models import GrantCall

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_administrator_gives_an_orphan_application_a_new_responsible(
    page, live_server, texts, review
):
    admin = texts
    treasurer = make_admin("tresoreria.prova", "treasurer")
    make_admin("junta.prova", "board")
    call = GrantCall.objects.create(body="Diputació Inventada", name="Medi marí", created_by=admin)
    grants.create_application(
        call,
        responsible=treasurer.person,
        department=Department.objects.get(name="General"),
        by=treasurer,
    )
    roles.remove_role(treasurer, "treasurer", by=admin, note="Plega (inventat).")

    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}/{settings.ADMIN_URL_PATH}/sense-responsable/")
    page.get_by_role("link", name="Canvia el responsable: Diputació Inventada: Medi marí").click()
    expect(page.get_by_role("heading", name="Responsable de la sol·licitud")).to_be_visible()
    expect(page.get_by_text("Tresoreria Prova ja no pot ser-ne responsable.")).to_be_visible()
    review("abans")

    page.get_by_label("Persona responsable").select_option(label="Junta Prova")
    page.get_by_label("Nota (opcional)").fill("Relleu acordat a la junta (inventat)")
    page.get_by_role("button", name="Desa el responsable").click()
    expect(page.get_by_text("Responsable canviat.")).to_be_visible()
    expect(page.get_by_text("ja no pot ser-ne responsable")).to_have_count(0)
    review("despres")

    page.goto(f"{live_server.url}/{settings.ADMIN_URL_PATH}/sense-responsable/")
    expect(page.get_by_role("heading", name="Cap objecte sense responsable")).to_be_visible()
