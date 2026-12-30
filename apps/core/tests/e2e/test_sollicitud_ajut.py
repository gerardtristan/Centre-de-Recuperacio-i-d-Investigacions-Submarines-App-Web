"""Sol·licitud d'ajut al navegador (T-M09A-19; P-M09A-A pas 2, B i C; AJ2, AJ3 i AJ4): el tresorer
revisa l'elegibilitat, crea la sol·licitud, en marca els documents i la presenta. Pantalles a 1280,
390 i 320 px. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.grants.models import GrantCall, GrantCallDocument

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_treasurer_prepares_and_submits_an_application(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresorer.prova", "treasurer")
    call = GrantCall.objects.create(
        body="Diputació Inventada", name="Medi marí", edition_label="2027", created_by=treasurer,
        max_resolution_days=90,
    )  # fmt: skip
    GrantCallDocument.objects.create(call=call, name="Memòria del projecte")
    login_admin(page, live_server.url, "tresorer.prova")
    page.goto(f"{live_server.url}{reverse('administration:grant_call', args=[call.pk])}")
    page.get_by_label("Resultat", exact=True).select_option("eligible")
    page.get_by_label("Notes de la revisió").fill("Entitat sense ànim de lucre: complert.")
    page.get_by_role("button", name="Desa la revisió").click()
    expect(page.get_by_text("Elegibilitat revisada.")).to_be_visible()

    page.get_by_role("link", name="Sol·licitud nova").click()
    page.get_by_label("Persona responsable").select_option(label="Tresorer Prova")
    page.get_by_label("Departament").select_option(label="General")
    page.get_by_label("Import previst").fill("2500")
    review("sollicitud-nova")
    page.get_by_role("button", name="Crea la sol·licitud").click()

    expect(page.get_by_role("heading", name="Sol·licitud núm.")).to_be_visible()
    page.get_by_role("button", name="Passa-la a «en preparació»").click()
    page.get_by_role("button", name="Marca'l a punt").click()
    page.get_by_label("Data de presentació").fill("2027-02-01")
    page.get_by_label("Número de registre d'entrada").fill("RE-2027-001")
    page.get_by_label("Import demanat").fill("3000")
    review("fitxa-sollicitud-en-preparacio")
    page.get_by_role("button", name="Marca-la presentada").click()
    expect(page.get_by_text("En preparació → Presentada")).to_be_visible()
    review("fitxa-sollicitud-presentada")
