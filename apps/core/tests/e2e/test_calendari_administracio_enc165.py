"""ENC-165 (a) (§6.43): el calendari de l'administració. A l'escriptori, la setmana en set
columnes; al mòbil, una agenda. De la setmana es passa al dia. Només dades inventades."""

import datetime

import pytest
from django.db.backends.postgresql.psycopg_any import DateRange
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.models import Session
from apps.activities.tests.helpers import a_place, an_open_course, an_open_outing, an_outing
from apps.activities.tests.test_attendance import enrolled
from apps.core.models import ClubDay
from apps.equipment.models import EquipmentAssignment, EquipmentItem, EquipmentType

from .conftest import login_admin, make_admin, settle

pytestmark = pytest.mark.e2e
MONDAY = datetime.date(2027, 6, 14)


def lesson(activity, kind, day, hours, place, *teachers):
    start, end = (
        timezone.make_aware(datetime.datetime.combine(day, datetime.time(hour))) for hour in hours
    )
    session = Session.objects.create(
        activity=activity, kind=kind, starts_at=start, ends_at=end, place=place
    )
    session.instructors.set([teacher.person for teacher in teachers])
    return session


def test_the_week_the_clashes_and_the_day(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    laia, oriol = make_admin("laia.prova", "instructor"), make_admin("oriol.prova", "instructor")
    room, pool = a_place(manager, prices=None), a_place(manager, prices=None)
    wednesday = MONDAY + datetime.timedelta(days=2)
    water = an_open_course(manager, title="Open Water", starts_on=wednesday, ends_on=wednesday)
    photo = an_open_course(manager, title="Fotografia submarina")
    lesson(water, "theory", wednesday, (19, 21), room, laia)
    lesson(water, "pool", wednesday + datetime.timedelta(days=1), (20, 22), pool, oriol, laia)
    lesson(photo, "theory", wednesday, (20, 22), pool, laia)
    saturday = MONDAY + datetime.timedelta(days=5)
    an_open_outing(manager, title="Sortida a les Medes", starts_on=saturday, ends_on=saturday)
    ClubDay.objects.create(date=MONDAY, name="Festa inventada", kind="holiday")
    kind = EquipmentType.objects.get(name="Jaquet")
    item = EquipmentItem.objects.create(type=kind, code="MAT-9001", size="M")
    EquipmentAssignment.objects.create(
        activity=water, enrolment=enrolled(water), equipment_type=kind, origin="club", item=item,
        period=DateRange(wednesday, wednesday + datetime.timedelta(days=1)), cost_cents=0,
        participant_price_cents=0, created_by=manager,
    )  # fmt: skip

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_calendar')}?data=2027-06-14")
    expect(page.get_by_role("heading", name="1 xoc")).to_be_visible()
    review("calendari-setmana")

    days = page.locator(".horario-dia")
    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    # La setmana és una graella: els set dies en una sola fila, i cap targeta no desborda.
    assert len({round(days.nth(i).bounding_box()["y"]) for i in range(7)}) == 1
    cards = page.locator(".setmana .horario-acte, .setmana .horario-dia")
    assert all(
        cards.nth(i).evaluate("c => c.scrollWidth <= c.clientWidth") for i in range(cards.count())
    )
    # ENC-143: un nom de festiu llarg parteix línia dins de la columna del dia.
    closed = days.nth(0).locator(":scope > p .estat")
    closed.evaluate("e => e.lastChild.textContent = ' Dilluns de Pasqua Granada inventada'")
    assert closed.evaluate("e => e.getBoundingClientRect().right"
                           " <= e.closest('li').getBoundingClientRect().right + 1")
    page.set_viewport_size({"width": 390, "height": 844})
    settle(page)
    assert days.nth(1).bounding_box()["y"] > days.nth(0).bounding_box()["y"]

    page.get_by_role("link", name="Dimecres 16/06").click()
    expect(page.get_by_role("heading", name="Dimecres 16/06/2027")).to_be_visible()
    expect(page.get_by_text("Laia Prova també és a «Fotografia submarina: teoria»")).to_be_visible()
    expect(page.get_by_text("Jaquet × 1")).to_have_count(2)  # surt i torna el mateix dia
    review("calendari-dia")
    page.get_by_role("link", name="La setmana").click()
    expect(page.get_by_role("heading", name="Setmana del 14/06 al 20/06/2027")).to_be_visible()


def test_the_four_weeks(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    pool = a_place(manager, prices=None)
    day = datetime.timedelta(days=1)
    water = an_open_course(
        manager, title="Open Water", max_places=1, starts_on=MONDAY + day, ends_on=MONDAY + 15 * day
    )
    enrolled(water)
    for week in (1, 8, 15):
        lesson(water, "pool", MONDAY + week * day, (19, 21), pool)
    for title, at in (("Sortida a les Medes", 5), ("Neteja del port de prova", 12)):
        an_open_outing(manager, title=title, starts_on=MONDAY + at * day, ends_on=MONDAY + at * day)
    an_outing(manager, title="Sortida a Tossa", starts_on=MONDAY + 12 * day,
              ends_on=MONDAY + 13 * day)  # fmt: skip
    ClubDay.objects.create(date=MONDAY + 10 * day, name="Festa inventada", kind="holiday")
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_calendar')}?data=2027-06-14")
    page.get_by_role("link", name="Quatre setmanes").click()
    expect(page.get_by_role("heading", name="Del 14/06 al 11/07/2027")).to_be_visible()
    review("calendari-mes")
    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    days, cards = page.locator(".cartelera-dia"), page.locator(".cartelera .horario-acte")
    assert len({round(days.nth(i).bounding_box()["y"]) for i in range(7)}) == 1
    assert all(
        cards.nth(i).evaluate("c => c.scrollWidth <= c.clientWidth") for i in range(cards.count())
    )
    page.get_by_role("link", name="Una setmana").click()
    expect(page.get_by_role("heading", name="Setmana del 14/06 al 20/06/2027")).to_be_visible()


def test_the_teacher_only_sees_their_sessions(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    laia, oriol = make_admin("laia.prova", "instructor"), make_admin("oriol.prova", "instructor")
    pool, course = a_place(manager, prices=None), an_open_course(manager, title="Open Water")
    lesson(course, "theory", MONDAY, (19, 21), pool, laia, oriol)
    lesson(an_open_course(manager, title="Curs d'altri"), "pool", MONDAY, (19, 21), pool, oriol)
    login_admin(page, live_server.url, laia.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_calendar')}?data=2027-06-14")
    expect(page.get_by_role("link", name="Open Water: teoria")).to_be_visible()
    expect(page.get_by_text("Curs d'altri")).to_have_count(0)
    expect(page.get_by_text("Xoc")).to_have_count(0)
    review("calendari-instructor")
