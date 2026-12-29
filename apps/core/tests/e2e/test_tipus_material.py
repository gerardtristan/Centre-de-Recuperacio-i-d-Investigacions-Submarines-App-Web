"""Tipus de material al navegador (ENC-039; VC-27; MT8): el responsable de material n'afegeix un,
veu on es fa servir un altre i el desactiva. Pantalles a 1280 i 390 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.helpers import an_open_outing
from apps.equipment.models import ActivityTypicalEquipment, EquipmentItem, EquipmentType
from apps.equipment.tests.test_needs import enrol

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_keeper_adds_and_deactivates_a_type(page, live_server, transactional_db, review):
    # Un tipus de la prova: la neteja no desfà els canvis a les files de les migracions.
    tank = EquipmentType.objects.create(
        name="Bombona inventada", sizing="litres", requires_review=True
    )
    EquipmentItem.objects.create(code="AMP-01", type=tank, litres=12, next_review_on="2027-09-01")
    outing = an_open_outing(make_admin("cursos.prova", "courses_manager"))
    ActivityTypicalEquipment.objects.create(
        activity=outing, equipment_type=tank, quantity_per_participant=1
    )
    enrol(outing, {f"need_{tank.pk}": "need", f"litres_{tank.pk}": 12})

    login_admin(page, live_server.url, make_admin("material.prova", "equipment_manager").login)
    page.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    page.locator("main").get_by_role("link", name="Catàleg de material").click()
    expect(page.get_by_role("heading", name="Catàleg de material", exact=True)).to_be_visible()
    page.get_by_label("Nom del tipus").fill("ampolla")
    page.get_by_role("button", name="Afegeix el tipus").click()
    expect(page.get_by_text("Ja hi ha un tipus que es diu «Ampolla».").first).to_be_visible()
    page.get_by_label("Nom del tipus").fill("Caputxa inventada")
    page.get_by_role("button", name="Afegeix el tipus").click()
    expect(page.get_by_text("Tipus de material afegit.")).to_be_visible()
    review("tipus-material")

    page.get_by_role("link", name="Canvia Bombona inventada").click()
    expect(page.get_by_text("1 inscripció demana aquest material")).to_be_visible()
    expect(page.get_by_label("Mida")).to_be_disabled()
    review("tipus-material-fitxa")
    page.get_by_label("Actiu").uncheck()
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_role("row", name="Bombona inventada")).to_contain_text("Desactivat")
    tank.refresh_from_db()
    assert (tank.active, tank.sizing, tank.requires_review) == (False, "litres", True)
