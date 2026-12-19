"""Convocatòries d'ajut al navegador (T-M09A-18; P-M09A-A, pas 1; AJ1 i AJ3): el tresorer en dona
d'alta una amb els documents, en veu la fitxa i la copia a l'edició següent. Pantalles a 1280, 390
i 320 px. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_treasurer_creates_and_copies_a_call(page, live_server, transactional_db, review):
    make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, "tresorer.prova")
    page.goto(f"{live_server.url}{reverse('administration:grants')}")
    expect(page.get_by_role("heading", name="Convocatòries d'ajut")).to_be_visible()
    page.get_by_role("link", name="Convocatòria nova").click()
    page.get_by_label("Organisme").fill("Diputació Inventada")
    page.get_by_label("Nom de la convocatòria").fill("Medi marí")
    page.get_by_label("Edició").fill("2027")
    page.get_by_label("Tancament").fill("2027-03-31")
    page.get_by_label("Import màxim").fill("3000")
    page.get_by_label("Documents requerits").fill("Memòria del projecte\nPressupost")
    review("convocatoria-nova")
    page.get_by_role("button", name="Desa la convocatòria").click()

    expect(page.get_by_role("heading", name="Medi marí 2027")).to_be_visible()
    expect(page.get_by_text("Pressupost")).to_be_visible()
    review("fitxa-convocatoria")

    page.get_by_role("button", name="Copia a l'edició següent").click()
    expect(page.get_by_role("heading", name="Edita la convocatòria")).to_be_visible()
    expect(page.get_by_label("Tancament")).to_have_value("")
    page.goto(f"{live_server.url}{reverse('administration:grants')}")
    expect(page.get_by_role("link", name="Medi marí 2027")).to_have_count(2)
    review("llista-ajuts")
