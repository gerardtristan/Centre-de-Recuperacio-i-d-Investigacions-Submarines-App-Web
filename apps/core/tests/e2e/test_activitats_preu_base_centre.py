"""Preu base per sortida del centre de busseig al navegador (R18-06; RN-M02-61): el responsable de
cursos i sortides hi arriba des de «Llocs», hi posa el preu d'un centre (amb motiu) i un canvi que
entra en vigor demà. Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades."""

import datetime

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from apps.equipment.models import CentrePrice, DiveCentre

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def test_manager_sets_the_base_price_of_a_centre(page, live_server, transactional_db, review):
    DiveCentre.objects.create(name="Centre de prova")
    manager = make_admin("cursos.prova", "courses_manager")
    login_admin(page, live_server.url, manager.login)
    menu_entry(page, "Llocs").click()
    expect(page.get_by_role("link", name="Preu base per centre")).to_be_visible()
    review("preu-base-centre-llocs")
    page.get_by_role("link", name="Preu base per centre").click()
    expect(page.get_by_role("heading", name="Preu base de les sortides per centre")).to_be_visible()
    expect(menu_entry(page, "Llocs")).to_have_attribute("aria-current", "page")
    review("preu-base-centre-buit")

    page.get_by_label("Centre de busseig").select_option(label="Centre de prova")
    page.get_by_label("Preu de soci").fill("45")
    page.get_by_label("Preu de no soci").fill("52")
    page.get_by_role("button", name="Desa el preu base").click()
    expect(page.locator("[data-errata]")).to_be_visible()  # sense motiu
    page.get_by_label("Motiu del canvi").fill("Preu de la sortida d'enguany (inventat).")
    page.get_by_role("button", name="Desa el preu base").click()
    expect(page.get_by_text("Preu base desat.")).to_be_visible()

    tomorrow = timezone.localdate() + datetime.timedelta(days=1)
    page.get_by_label("Centre de busseig").select_option(label="Centre de prova")
    page.get_by_label("Preu de soci").fill("50")
    page.get_by_label("Preu de no soci").fill("52")
    page.get_by_label("Vigent des del").fill(tomorrow.isoformat())
    page.get_by_label("Motiu del canvi").fill("Puja de preu des de demà (inventat).")
    page.get_by_role("button", name="Desa el preu base").click()
    expect(page.get_by_text("Preu base desat.")).to_be_visible()
    expect(page.get_by_role("table").first).to_contain_text("50,00 € / 52,00 € des del")
    expect(page.get_by_role("table").last).to_contain_text("Futur")
    review("preu-base-centre")
    assert CentrePrice.objects.count() == 2
