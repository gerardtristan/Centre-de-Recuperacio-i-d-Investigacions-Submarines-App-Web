"""La tria del material a la inscripció (T-DX-230; ENC-148; design-system §6.49): «El porto / El
necessito» és un segmentat curt, no dos pous a tota l'amplada, i un opcional és una casella amb la
talla a sota. Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import catalogue, services, states
from apps.activities.models import OutingType
from apps.activities.tests.helpers import a_personal_account
from apps.core.models import LegalText
from apps.equipment.models import ActivityTypicalEquipment, EquipmentType
from conftest import PASSWORD

from .conftest import make_admin

pytestmark = pytest.mark.e2e


def test_the_equipment_choice_is_short_and_an_optional_asks_for_its_size(
    page, live_server, transactional_db, review
):
    LegalText.objects.create(kind="privacy", version=1, content="Política inventada.")
    manager = make_admin("cursos.prova", "courses_manager")
    outing = services.create_outing(
        by=manager, outing_type=OutingType.objects.get(name="Sortida de busseig"),
        title="Sortida inventada amb material", starts_on=datetime.date(2027, 6, 14),
        ends_on=datetime.date(2027, 6, 14), max_places=10, responsible=manager.person,
        registration_closes_at=timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        price_member_cents=4500, price_non_member_cents=6000, open_to_non_members=True,
        meeting_point="Port inventat", place=catalogue.create_place(by=manager, name="Cala"),
    )  # fmt: skip
    jacket = EquipmentType.objects.create(
        name="Jaqueta inventada", sizing=EquipmentType.Sizing.NONE
    )
    ActivityTypicalEquipment.objects.create(
        activity=outing, equipment_type=jacket, quantity_per_participant=1
    )
    ActivityTypicalEquipment.objects.create(
        activity=outing, equipment_type=EquipmentType.objects.get(name="Aletes"),
        is_required=False, quantity_per_participant=1,
    )  # fmt: skip
    states.publish(outing, by=manager)
    account = a_personal_account()
    account.set_password(PASSWORD)
    account.save()

    enrol = reverse("activities:member_enrol", args=[outing.pk])
    page.goto(f"{live_server.url}/entrar/?next={enrol}")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{live_server.url}{enrol}")
    review("inscripcio-material")
    need = page.locator('input[type="radio"][value="need"]')
    label = page.locator("label", has=need)
    for width in (1280, 390):
        page.set_viewport_size({"width": width, "height": 900})
        box = label.bounding_box()
        assert box["width"] <= 200 and box["height"] >= 40, (width, box)
    page.get_by_role("button", name="Inscriu-me").click()  # sense respondre, no s'envia res
    expect(page.get_by_text("Falta dir si el portes o el necessites.")).to_be_visible()
    label.click()  # tota l'opció és clicable
    expect(need).to_be_checked()
    page.get_by_label("Aletes en vull").check()
    page.get_by_role("button", name="Inscriu-me").click()
    expect(page.get_by_text("Escriu la talla.")).to_be_visible()
    review("inscripcio-material-errors")
    page.get_by_label("Talla: Aletes").fill("42")
    page.get_by_label("Data de naixement").fill("1990-05-01")
    page.get_by_role("button", name="Inscriu-me").click()
    expect(page.get_by_text("Inscripció feta")).to_be_visible()
