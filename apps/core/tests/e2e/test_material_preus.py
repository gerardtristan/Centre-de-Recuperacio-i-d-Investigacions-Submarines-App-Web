"""«Costos i preus» del material d'una activitat al navegador (ENC-151 b): tots alhora, un a un i
l'avís quan el preu és més baix que el cost. A 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.helpers import an_outing
from apps.activities.tests.test_attendance import enrolled
from apps.equipment import assignments, inventory
from apps.equipment.models import (
    CentreRate,
    DiveCentre,
    EquipmentAssignment,
    EquipmentType,
    UsageRate,
)

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_enc_151_b_costs_and_prices_together_and_one_by_one(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresorer.prova", "treasurer", "courses_manager")
    activity, jacket = an_outing(treasurer), EquipmentType.objects.get(name="Jaquet")
    centre = DiveCentre.objects.create(name="Centre inventat")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=jacket, cost_cents=1000,
        member_price_cents=1200, valid_from=activity.starts_on, created_by=treasurer,
    )  # fmt: skip
    UsageRate.objects.create(
        equipment_type=jacket, cost_per_day_cents=200, valid_from=activity.starts_on
    )
    for name in ("Alumna", "Benet"):
        assignments.assign_rented(enrolled(activity, name), jacket, centre, by=treasurer)
    piece = inventory.create_item(equipment_type=jacket, by=treasurer, size="M")
    assignments.assign_club(enrolled(activity, "Carla"), piece, by=treasurer)
    login_admin(page, live_server.url, treasurer.login)

    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    page.get_by_role("link", name="Costos i preus").click()
    expect(page.get_by_text("El club hi guanya 2,00")).to_be_visible()
    review("material-costos")
    row = page.get_by_role("row", name="Centre inventat")
    row.get_by_label("Preu per unitat").fill("9")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_text("Cal el motiu: algun import no és el predeterminat.")).to_be_visible()
    page.get_by_label("Motiu del canvi").fill("Oferta inventada")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_text("El club hi perd 1,00")).to_be_visible()
    review("material-costos-perdua")
    page.get_by_role("button", name="Desa igualment").click()
    expect(page.get_by_text("S'han desat els imports de 2 assignacions.")).to_be_visible()

    page.get_by_role("row", name="Centre inventat").get_by_role("link", name="Un a un").click()
    expect(page.get_by_role("heading", name="Jaquet, un a un")).to_be_visible()
    page.get_by_role("row", name="Benet").get_by_label("Cost per unitat").fill("8,50")
    page.get_by_label("Motiu del canvi").fill("Descompte inventat")
    review("material-costos-un-a-un")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_text("S'han desat els imports d'1 assignació.")).to_be_visible()
    expect(page.get_by_text("No tots tenen el mateix import")).to_be_visible()
    rows = EquipmentAssignment.objects.filter(origin="rented").order_by("pk")
    assert list(rows.values_list("cost_cents", "participant_price_cents")) == [
        (1000, 900), (850, 900),
    ]  # fmt: skip
