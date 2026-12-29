"""Cost de material previst a la fitxa de l'activitat al navegador (ENC-149; RN-M09-06; C7): surt
sol i diu quin cost hi falta. Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades
inventades."""

import datetime

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import services
from apps.activities.tests.helpers import an_outing
from apps.core.charges import euros
from apps.equipment import typical
from apps.equipment.models import EquipmentType, UsageRate

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_page_shows_the_forecast_and_follows_the_dates(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    keeper = make_admin("material.prova", "equipment_manager")
    jacket, torch = (EquipmentType.objects.get(name=n) for n in ("Jaquet", "Llanterna"))
    UsageRate.objects.create(
        equipment_type=jacket, cost_per_day_cents=500, valid_from=datetime.date(2020, 1, 1)
    )
    outing = an_outing(manager, responsible=manager.person)  # dos dies
    total = page.locator("dl div", has_text="Previst per a tota l'activitat")
    typical.set_activity_lines(outing, {jacket: 1, torch: 1}, by=keeper)

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    expect(page.get_by_role("heading", name="Cost de material previst")).to_be_visible()
    expect(page.get_by_text("Falta el cost de Llanterna.")).to_be_visible()
    expect(total).to_contain_text(euros(500 * 2 * outing.max_places))
    review("activitats-cost-material")

    services.update_activity(outing, by=manager, ends_on=outing.starts_on)
    page.reload()
    expect(total).to_contain_text(euros(500 * outing.max_places))
