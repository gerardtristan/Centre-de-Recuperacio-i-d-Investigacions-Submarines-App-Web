"""ENC-171 (a) al navegador: una instructora diu quan pot fer classe, i qui gestiona activitats
ho veu i ho apunta per ella. Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import datetime
import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import InstructorAvailability
from apps.activities.tests.helpers import a_place, an_open_course

from .conftest import login_admin, make_admin
from .test_calendari_administracio_enc165 import lesson

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]
MONDAY = datetime.date(2027, 6, 14)
INDEX = reverse("administration:instructor_availability")


def test_when_an_instructor_can_teach(page, live_server, transactional_db, browser, review):
    manager = make_admin("cursos.prova", "courses_manager")
    laia = make_admin("laia.prova", "instructor")
    course = an_open_course(manager, title="Open Water", starts_on=MONDAY, ends_on=MONDAY)
    session = lesson(course, "pool", MONDAY, (10, 11), a_place(manager, prices=None))
    session.instructors.set([laia.person])
    weekly = {"can": True, "starts_on": MONDAY, "weekly": True}
    InstructorAvailability.objects.create(person=laia.person, **weekly)

    login_admin(page, live_server.url, laia.login)
    page.goto(live_server.url + INDEX)
    expect(page.get_by_role("heading", name="Quan puc fer classe")).to_be_visible()
    page.get_by_label("No puc fer classe").check()
    page.get_by_label("Dia", exact=True).fill("2027-06-14")
    page.get_by_label("Des de les").fill("09:00")
    page.get_by_label("Fins a les").fill("12:00")
    page.get_by_role("button", name="Desa la disponibilitat").click()
    expect(page.get_by_text("Desat.")).to_be_visible()
    expect(page.get_by_text("Cada dilluns, des del 14/06/2027")).to_be_visible()
    review("disponibilitat-meva")
    page.get_by_role("button", name="Desa la disponibilitat").click()
    expect(page.get_by_role("alert").first).to_be_visible()
    review("disponibilitat-error")

    other = browser.new_page()
    login_admin(other, live_server.url, manager.login)
    other.goto(live_server.url + INDEX)
    other.get_by_role("link", name=re.compile("^Quan pot.*Laia Prova")).click()
    expect(other.get_by_role("heading", name="Quan pot: Laia Prova")).to_be_visible()
    other.close()


def test_the_list_of_instructors(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    for name in ("jordi.prova", "laia.prova"):
        make_admin(name, "instructor")
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + INDEX)
    review("disponibilitat-llista")
