# ruff: noqa: F811
"""ENC-165 (c) (decisió 134): les quatre setmanes del calendari. Només dades inventades."""

import datetime

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity
from apps.core.models import ClubDay, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_course, an_open_outing, an_outing
from .test_attendance import enrolled, manager, opened  # noqa: F401 (fixture)
from .test_calendari_enc165 import MONDAY, course, lesson, page, pool, staff  # noqa: F401

pytestmark = pytest.mark.django_db
S = Activity.Status
WEEK = datetime.timedelta(days=7)
URL = reverse("administration:activity_calendar_month")
MONTH = f"{URL}?data=2027-06-16"


def cell(html, day):
    """El que surt en un dia."""
    start = html.index(f'data-dia="{day:%Y-%m-%d}"')
    end = html.find("data-dia=", start + 10)
    return html[start:end]


def test_each_activity_once_on_its_day_with_its_status(staff, manager, pool):
    ClubDay.objects.create(date=MONDAY, name="Festa inventada", kind="holiday")
    long = course(manager, "Curs llarg", starts_on=MONDAY, ends_on=MONDAY + 3 * WEEK)
    for week in range(3):
        lesson(long, pool, (19, 21), day=MONDAY + week * WEEK)
    an_outing(manager, title="Un esborrany", starts_on=MONDAY, ends_on=MONDAY)
    an_open_outing(manager, title="Una d'oberta", starts_on=MONDAY + WEEK, ends_on=MONDAY + WEEK)
    full = an_open_outing(manager, title="Una de plena", max_places=1)
    enrolled(full)
    opened(an_outing(manager, title="Una de feta"), S.DONE)
    opened(an_outing(manager, title="Una suspesa"), S.CANCELLED)
    later = an_outing(manager, title="Una altra", starts_on=MONDAY + 4 * WEEK,
                      ends_on=MONDAY + 4 * WEEK)  # fmt: skip

    html = page(staff, MONTH)
    assert "Del 14/06 al 11/07/2027" in html and html.count("data-dia=") == 28
    assert html.count(">Curs llarg</a>") == 1
    assert "Una suspesa" not in html and "Una altra" not in html
    first = cell(html, MONDAY)
    assert "Festiu: Festa inventada" in first and "Curs llarg" in first
    assert "○</span> Esborrany" in first and "arrossega-la" in html
    assert "■</span> Plena" in first and "✓</span> Feta" in first
    assert "●</span> Oberta" in cell(html, MONDAY + WEEK)
    assert reverse("administration:activity_detail", args=[full.pk]) in first
    assert later.title in page(staff, f"{URL}?data=2027-07-12")


def test_a_course_under_way_is_on_the_day_of_its_next_session(staff, manager, pool):
    today = timezone.localdate()
    started = course(
        manager, "Curs començat", starts_on=today - WEEK, ends_on=today + WEEK,
        registration_closes_at=timezone.now() - 2 * WEEK,
    )  # fmt: skip
    lesson(started, pool, (19, 21), day=today - WEEK)
    lesson(started, pool, (19, 21), day=today + WEEK)
    html = page(staff, URL)
    assert html.count(">Curs començat</a>") == 1 and "Curs començat" in cell(html, today + WEEK)


def test_the_teacher_sees_their_activities_on_their_days(login_as, make_admin, manager, pool):
    """Criteri 1: ni una activitat d'altri, ni el dia que la dona un company."""
    own = make_admin(Role.Code.INSTRUCTOR)
    shared = course(manager, "Curs meu", starts_on=MONDAY)
    lesson(shared, pool, (19, 21))
    mine = lesson(shared, pool, (19, 21), own.person, day=MONDAY + WEEK)
    lesson(a_course(manager, title="Esborrany meu"), pool, (8, 9), own.person)
    lesson(course(manager, "Curs d'altri"), pool, (19, 21))
    an_open_outing(manager, title="Sortida d'altri")
    html = page(login_as(own, AREA_ADMIN), MONTH)
    assert "Curs meu" in cell(html, MONDAY + WEEK) and html.count("Curs meu") == 1
    assert "altri" not in html and "Esborrany meu" not in html
    assert "arrossega-la" not in html  # no en pot moure cap
    assert reverse("administration:attendance_roll_session", args=[shared.pk, mine.pk]) in html


def test_an_empty_month_and_who_enters(staff, login_as, make_admin):
    assert "Aquestes setmanes no hi ha cap activitat." in page(staff, MONTH)
    assert login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN).get(URL).status_code == 404


def test_the_queries_do_not_grow(staff, manager, pool, django_assert_max_num_queries):
    def one_more(n):
        lesson(course(manager, f"Curs {n}"), pool, (19, 21))
        enrolled(an_open_outing(manager, title=f"Sortida {n}"))

    one_more(0)
    with CaptureQueriesContext(connection) as few:
        page(staff, MONTH)
    for n in range(1, 5):
        one_more(n)
    with django_assert_max_num_queries(len(few)):
        page(staff, MONTH)
