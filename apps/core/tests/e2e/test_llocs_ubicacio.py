"""Lloc amb ubicació i centre de busseig nou al moment, al navegador (R18-05; P-1102; RN-M02-63):
qui té el permís de centres crea un lloc amb coordenades i un centre nou, i a la fitxa hi surt
l'enllaç «Obre al mapa» (mai un mapa incrustat); el responsable de cursos i sortides, que només
consulta els centres, no veu el camp del centre nou. Pantalles a 1280, 390 i 320 px (clar i fosc).
Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import Place
from apps.equipment.models import DiveCentre

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

OSM = "https://www.openstreetmap.org/?mlat=41.385064&mlon=2.173404#map=14/41.385064/2.173404"


def test_a_place_with_location_and_a_new_centre(page, live_server, transactional_db, review):
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:place_add')}")
    page.get_by_label("Nom").fill("Cala inventada")
    page.get_by_label("Latitud").fill("41,385064")
    page.get_by_label("Longitud").fill("2.173404")
    page.get_by_label("O crea un centre de busseig nou").fill("Centre inventat")
    review("lloc-nou-amb-ubicacio")
    page.get_by_role("button", name="Crea el lloc").click()
    expect(page.get_by_text("Lloc creat.")).to_be_visible()

    link = page.get_by_role("link", name="Obre al mapa")
    expect(link).to_have_attribute("href", OSM)
    expect(link).to_have_attribute("target", "_blank")
    expect(link).to_have_attribute("rel", "noopener noreferrer")
    expect(page.locator("iframe")).to_have_count(0)
    review("lloc-fitxa-amb-mapa")
    assert Place.objects.get().latitude is not None
    assert DiveCentre.objects.get().name == "Centre inventat"


def test_the_manager_does_not_see_the_new_centre_field(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:place_add')}")
    expect(page.get_by_label("Latitud")).to_be_visible()
    expect(page.get_by_label("O crea un centre de busseig nou")).to_have_count(0)
    page.get_by_label("Nom").fill("Cala amb un sol camp")
    page.get_by_label("Latitud").fill("41")
    page.get_by_role("button", name="Crea el lloc").click()
    expect(page.locator("[data-errata]")).to_be_visible()  # tots dos camps o cap
    review("lloc-nou-error")
    assert not Place.objects.exists()
