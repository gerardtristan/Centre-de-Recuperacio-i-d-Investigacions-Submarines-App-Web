"""ENC-171 (b) al navegador: el quadrant de la setmana proposa qui dona les sessions que no té
ningú, diu per què en falta una i només desa amb «Confirma i avisa». Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.helpers import a_place, an_open_course
from apps.activities.tests.test_disponibilitat_enc171 import said
from apps.activities.tests.test_reassignar_enc165 import teacher, teachers

from .conftest import login_admin, make_admin
from .test_calendari_administracio_enc165 import lesson

pytestmark = pytest.mark.e2e
MONDAY = datetime.date(2027, 6, 14)
SUNDAY = MONDAY + datetime.timedelta(days=6)


def test_the_week_roster(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    laia, oriol = teacher("Laia"), teacher("Oriol")
    teacher("Jordi")  # no ha dit res
    said(laia, until=SUNDAY), said(oriol, hours=(9, 12))
    pool = a_place(manager, prices=None)
    water = an_open_course(manager, title="Open Water", starts_on=MONDAY, ends_on=SUNDAY)
    first = lesson(water, "pool", MONDAY, (10, 11), pool)
    second = lesson(water, "theory", MONDAY, (18, 20), pool)
    third = lesson(water, "theory", MONDAY, (19, 21), pool)

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:instructor_roster')}?data=2027-06-14")
    expect(page.get_by_role("heading", name="3 sessions sense instructor")).to_be_visible()
    review("quadrant")
    page.get_by_role("link", name="Proposa").click()
    expect(page.get_by_role("heading", name="En falta 1 per cobrir")).to_be_visible()
    expect(page.get_by_text("No han dit si poden:")).to_be_visible()
    review("quadrant-proposta")
    assert not teachers(first) | teachers(second) | teachers(third)
    expect(page.locator(".reten-sessio.es-proposada")).to_have_count(2)
    page.set_viewport_size({"width": 390, "height": 844})
    expect(page.locator(".reten-persona").first).to_be_in_viewport()  # la columna dels noms, fixa
    page.set_viewport_size({"width": 1280, "height": 900})
    page.get_by_role("button", name="Confirma i avisa").first.click()
    expect(page.get_by_text("Fet: 2 sessions ja tenen instructor.")).to_be_visible()
    expect(page.get_by_role("heading", name="1 sessió sense instructor")).to_be_visible()
    assert teachers(first) == {"Oriol"} and teachers(second) | teachers(third) == {"Laia"}
