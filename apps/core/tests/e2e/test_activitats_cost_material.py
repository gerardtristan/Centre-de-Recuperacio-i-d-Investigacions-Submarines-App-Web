"""Cost de material previst a la fitxa de l'activitat al navegador (T-M02-40c; CA-M02-45): el
responsable de cursos i sortides canvia el cost d'una sortida seva, primer sense motiu (error) i
després amb motiu. Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import catalogue, services
from apps.activities.models import Activity, OutingType
from apps.equipment import typical
from apps.equipment.models import EquipmentType, UsageRate

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def an_outing(manager):
    place = catalogue.create_place(by=manager, name="Cala inventada")
    return services.create_outing(
        by=manager, outing_type=OutingType.objects.get(name="Sortida de busseig"), place=place,
        title="Sortida inventada a la cala", starts_on=datetime.date(2027, 6, 14),
        ends_on=datetime.date(2027, 6, 14), max_places=10, responsible=manager.person,
        registration_closes_at=timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        price_member_cents=5000, price_non_member_cents=6000,
    )  # fmt: skip


def test_manager_changes_the_material_cost_with_a_note(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(manager)
    Activity.objects.filter(pk=outing.pk).update(
        standard_material_cost_cents=2500, material_cost_cents=2500
    )

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    expect(page.get_by_role("heading", name="Cost de material previst")).to_be_visible()
    page.get_by_label("Cost de material previst per participant").fill("18")
    page.get_by_role("button", name="Desa el cost previst").click()
    expect(page.locator("[data-errata]")).to_contain_text("Cal dir per què")
    page.get_by_label("Motiu si no és l'estàndard").fill("Material propi del club (inventat).")
    page.get_by_role("button", name="Desa el cost previst").click()
    expect(page.get_by_text("Cost de material previst desat.")).to_be_visible()
    expect(page.get_by_text("Material propi del club (inventat).").first).to_be_visible()
    review("activitats-cost-material")
    assert Activity.objects.get().material_cost_cents == 1800


def test_the_page_warns_that_the_material_changed_and_recalculates(
    page, live_server, transactional_db, review
):
    """ENC-056 (P-1072 C; RN-M02-43; CA-M02-62): el material canvia després de crear l'activitat."""
    manager = make_admin("cursos.prova", "courses_manager")
    keeper = make_admin("material.prova", "equipment_manager")
    jacket = EquipmentType.objects.get(name="Jaquet")
    UsageRate.objects.create(
        equipment_type=jacket, cost_per_day_cents=500, valid_from=datetime.date(2020, 1, 1)
    )
    outing = an_outing(manager)
    typical.set_activity_lines(outing, {jacket: 2}, by=keeper)

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    notice = page.get_by_text("El material de l'activitat ha canviat.")
    expect(notice).to_be_visible()
    page.get_by_text("Recalcula el cost previst").click()
    review("activitats-cost-material-canviat")
    page.get_by_role("button", name="Sí, recalcula'l").click()
    expect(page.get_by_text("Cost de material previst recalculat.")).to_be_visible()
    expect(notice).to_have_count(0)
    assert Activity.objects.get().material_cost_cents == 1000

    # P-1231 B (decisió 131): la sortida passa a durar dos dies.
    services.update_activity(outing, by=manager, ends_on=datetime.date(2027, 6, 15))
    page.reload()
    notice = page.get_by_text("Les dates o el lloc de l'activitat han canviat.")
    expect(notice).to_be_visible()
    page.get_by_text("Recalcula el cost previst").click()
    review("activitats-cost-dates-canviades")
    page.get_by_role("button", name="Sí, recalcula'l").click()
    expect(notice).to_have_count(0)
    assert Activity.objects.get().material_cost_cents == 2000
