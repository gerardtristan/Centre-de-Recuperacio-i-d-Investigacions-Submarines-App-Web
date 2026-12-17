"""Ajustos sense codis (P1-2a de l'auditoria del disseny; decisió 117, P-992) al navegador: la
llista d'un apartat diu el nom de cada ajust i les opcions en català, sense claus; a la fitxa,
la clau només surt dins de «Detalls tècnics», plegat. Pantalles a 1280, 390 i 320 px. Dades
inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

MODE = "activities.default_requirements_mode"


def test_the_settings_speak_catalan_and_hide_the_key(page, live_server, transactional_db, review):
    admin = make_admin("cursos.prova", "administrator", "courses_manager")
    login_admin(page, live_server.url, admin.login)

    page.goto(f"{live_server.url}{reverse('administration:settings_section', args=['activities'])}")
    expect(page.get_by_role("heading", name="Ajustos d'activitats")).to_be_visible()
    name = "Fotos de les sortides de medi ambient (opció de la junta)"
    expect(page.get_by_role("rowheader", name=name)).to_be_visible()
    expect(page.get_by_text("activities.", exact=False)).to_have_count(0)
    review("ajustos-activitats")

    name = "Canvia: Mode dels requisits per defecte (avís o bloqueig)"
    page.get_by_role("link", name=name).click()
    key = page.get_by_text(MODE)
    expect(key).to_be_hidden()
    expect(page.get_by_label("Valor nou")).to_contain_text("Bloqueig")
    page.get_by_text("Detalls tècnics").click()
    expect(key).to_be_visible()
    review("fitxa-mode-requisits")


def test_p_997_the_administrator_changes_a_website_setting(
    page, live_server, transactional_db, review
):
    """P-997 A: l'administrador, sense cap altre rol, edita els ajustos de la web sense cel·la."""
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)

    page.goto(f"{live_server.url}{reverse('administration:settings_section', args=['website'])}")
    page.get_by_role("link", name="Canvia: Vídeos de YouTube a la web").click()
    expect(page.get_by_label("Valor nou")).to_be_visible()
    review("fitxa-youtube-administrador")
