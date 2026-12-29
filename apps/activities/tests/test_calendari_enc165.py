# ruff: noqa: F811
"""ENC-165 (a) (decisió 134): el calendari de l'administració, per setmana i per dia, amb els xocs.
Només dades inventades."""

import datetime

import pytest
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities.models import Activity, Enrolment, ProgrammeBlock, Session
from apps.core.models import ClubDay, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import a_course, a_place, an_outing
from .test_attendance import enrolled, manager, opened  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
MONDAY = datetime.date(2027, 6, 14)
WEEK = f"{reverse('administration:activity_calendar')}?data=2027-06-16"
DAY = f"{reverse('administration:activity_calendar_day')}?data=2027-06-14"
CLASH = '<span aria-hidden="true">!</span> Xoc'


def lesson(activity, place, hours, *teachers, day=MONDAY, **fields):
    start, end = (
        timezone.make_aware(datetime.datetime.combine(day, datetime.time(hour))) for hour in hours
    )
    session = Session.objects.create(
        activity=activity, kind="pool", starts_at=start, ends_at=end, place=place, **fields
    )
    session.instructors.set(teachers)
    return session


def page(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return main_of(response.content.decode())


@pytest.fixture
def pool(manager):
    return a_place(manager)


@pytest.fixture
def staff(login_as, manager):
    return login_as(manager, AREA_ADMIN)


def course(manager, title, **fields):
    return opened(a_course(manager, title=title, **fields))


def test_the_week_has_every_session_and_every_activity(staff, manager, pool):
    lesson(course(manager, "Curs A"), pool, (19, 21))
    lesson(a_course(manager, title="Curs en esborrany"), pool, (9, 10))
    lesson(course(manager, "Curs B"), pool, (12, 13), cancelled=True, cancellation_reason="Vent")
    gone = an_outing(manager, title="Sortida suspesa")
    opened(gone, Activity.Status.CANCELLED)
    trip = an_outing(manager, title="Sortida de dos dies")  # 14 i 15 de juny
    # D'un altre dia: surt a l'altra setmana, també si a UTC encara és diumenge.
    lesson(course(manager, "Curs C"), pool, (0, 1), day=MONDAY + datetime.timedelta(days=7))

    html = page(staff, WEEK)
    assert "Setmana del 14/06 al 20/06/2027" in html
    assert "Curs A: piscina" in html and "19:00–21:00" in html and pool.name in html
    assert "Curs en esborrany" in html
    assert html.count("Sortida de dos dies") == 2 and "del 14/06 al 15/06" in html
    for absent in ("Curs B", "Sortida suspesa", "Curs C"):
        assert absent not in html
    assert reverse("administration:activity_detail", args=[trip.pk]) in html
    assert "Curs C: piscina" in page(staff, WEEK.replace("06-16", "06-21"))
    assert CLASH not in html


def test_the_same_teacher_or_place_at_the_same_hour_is_a_clash(staff, manager, make_admin, pool):
    laia = make_admin(R.INSTRUCTOR).person
    sea = a_place(manager, prices=None)
    lesson(course(manager, "Curs A"), pool, (19, 21), laia)
    lesson(course(manager, "Curs B"), sea, (20, 22), laia)
    lesson(course(manager, "Curs C"), pool, (20, 21))
    html = page(staff, WEEK)
    assert "2 xocs" in html and html.count(CLASH) == 3
    assert "Instructor · dilluns 14/06, de 20:00 a 21:00" in html
    assert "Lloc · dilluns 14/06, de 20:00 a 21:00" in html
    day = page(staff, DAY)
    assert f"{laia.first_name} també és a «Curs B: piscina» (20:00–22:00)" in day
    assert f"{pool.name} també és el lloc de «Curs C: piscina» (20:00–21:00)" in day


def test_to_start_when_the_other_ends_is_not_a_clash(staff, manager, make_admin, pool):
    laia = make_admin(R.INSTRUCTOR).person
    lesson(course(manager, "Curs A"), pool, (19, 21), laia)
    lesson(course(manager, "Curs B"), pool, (21, 22), laia)
    assert CLASH not in page(staff, WEEK)


def test_two_groups_of_one_activity_share_the_place(staff, manager, pool):
    activity = course(manager, "Curs A")
    lesson(activity, pool, (19, 21))
    lesson(activity, pool, (19, 21))
    assert CLASH not in page(staff, WEEK)


def test_an_activity_takes_its_programme_or_the_whole_day(staff, manager, pool):
    trip = an_outing(manager, title="Sortida A", place=pool, ends_on=MONDAY)
    lesson(course(manager, "Curs A"), pool, (19, 21))
    html = page(staff, WEEK)
    assert "Sense horari" in html and "1 xoc" in html  # no se sap a quina hora hi són
    for order, (starts, ends) in enumerate([(9, 12), (13, None)], start=1):
        ProgrammeBlock.objects.create(
            activity=trip, order=order, label="Bloc", starts_at=datetime.time(starts),
            ends_at=ends and datetime.time(ends),
        )  # fmt: skip
    html = page(staff, WEEK)
    assert "09:00–13:00" in html and CLASH not in html


@pytest.fixture
def two_teachers(manager, make_admin, pool):
    """`own` i `mate` fan juntes una sessió; a la mateixa hora, `mate` en té una altra, i al mateix
    lloc hi ha la d'un altre curs."""
    own, mate = make_admin(R.INSTRUCTOR), make_admin(R.INSTRUCTOR)
    mate.person.first_name = "Companya"
    mate.person.save()
    shared = lesson(course(manager, "Curs meu"), pool, (19, 21), own.person, mate.person)
    lesson(course(manager, "Curs d'altri"), pool, (19, 21), mate.person)
    lesson(a_course(manager, title="Esborrany meu"), pool, (8, 9), own.person)
    an_outing(manager, title="Sortida d'altri")
    return own, shared


@pytest.mark.parametrize("url", [WEEK, DAY])
def test_the_teacher_sees_only_their_sessions_also_in_the_clashes(login_as, two_teachers, url):
    """Criteri 1: ni la sessió, ni l'activitat, ni el nom de ningú altre."""
    own, shared = two_teachers
    html = page(login_as(own, AREA_ADMIN), url)
    assert "Curs meu: piscina" in html
    roll = reverse("administration:attendance_roll_session", args=[shared.activity_id, shared.pk])
    assert roll in html
    for absent in ("altri", "Companya", "Esborrany meu", "Xoc", "també", "xocs-titol"):
        assert absent not in html


def test_the_teacher_sees_a_clash_between_their_own_sessions(
    login_as, manager, make_admin, two_teachers
):
    own, _shared = two_teachers
    lesson(course(manager, "Curs meu B"), a_place(manager, prices=None), (20, 22), own.person)
    html = page(login_as(own, AREA_ADMIN), WEEK)
    assert "1 xoc" in html and html.count(CLASH) == 2 and "altri" not in html


def test_the_day_counts_the_enrolled_without_names(staff, manager, pool):
    activity = course(manager, "Curs A")
    lesson(activity, pool, (19, 21))
    enrolled(activity, "Alumnainventada")
    enrolled(activity, "Altra", Enrolment.Status.WAITLISTED)
    people = reverse("administration:activity_participants", args=[activity.pk])
    html = page(staff, DAY)
    assert "1 inscrit<" in html and people in html and "Alumnainventada" not in html
    RolePermission.objects.filter(permission_code="activities.participants.view").delete()
    html = page(staff, DAY)
    assert "Curs A" in html and people not in html and "inscrit" not in html


def test_the_material_needs_its_permission(staff, manager):
    assert "Surt" in page(staff, DAY)
    RolePermission.objects.filter(permission_code="equipment.participants.view").delete()
    assert "Surt" not in page(staff, DAY)


def test_a_holiday_is_not_a_closed_day(staff):
    day = ClubDay.objects.create(date=MONDAY, name="Festa inventada", kind="holiday")
    assert "</span> Festiu: Festa inventada</span>" in page(staff, WEEK)
    html = page(staff, DAY)
    assert "Festiu: Festa inventada" in html and "està tancat" not in html
    ClubDay.objects.filter(pk=day.pk).update(kind="closed")
    assert "El club està tancat: Festa inventada." in page(staff, DAY)
    assert "</span> El club tanca: Festa inventada</span>" in page(staff, WEEK)


@pytest.mark.parametrize("name", ["activity_calendar", "activity_calendar_day"])
def test_only_for_who_manages_or_teaches(login_as, make_admin, client, name):
    url = reverse(f"administration:{name}")
    assert client.get(url).status_code == 302  # sense sessió, a l'entrada
    for role in (R.SECRETARY, R.BOARD, R.EQUIPMENT_MANAGER):
        assert login_as(make_admin(role), AREA_ADMIN).get(url).status_code == 404, role
    allowed = login_as(make_admin(R.INSTRUCTOR), AREA_ADMIN)
    assert allowed.get(url).status_code == 200
    assert allowed.post(url).status_code == 405


@pytest.mark.parametrize("asked", ["", "ahir", "0001-01-01", "9999-12-31"])
def test_a_senseless_date_is_today(staff, asked):
    today = timezone.localdate()
    url = reverse("administration:activity_calendar_day")
    assert f"{today:%d/%m/%Y}" in page(staff, f"{url}?data={asked}")
    assert 'aria-current="date"' in page(staff, WEEK.split("?")[0] + f"?data={asked}")


@pytest.mark.parametrize("url", [WEEK, DAY])
def test_the_queries_do_not_grow_with_the_activities(
    staff, manager, make_admin, pool, url, django_assert_max_num_queries
):
    laia = make_admin(R.INSTRUCTOR).person

    def one_more(n):
        lesson(course(manager, f"Curs {n}"), pool, (19, 21), laia)
        an_outing(manager, title=f"Sortida {n}", place=pool)

    one_more(0)
    with CaptureQueriesContext(connection) as few:
        page(staff, url)
    for n in range(1, 5):
        one_more(n)
    with django_assert_max_num_queries(len(few)):
        page(staff, url)


@override_settings(SHOW_UNDER_CONSTRUCTION=True)
def test_the_old_address_leads_here_only_from_the_administration(
    login_as,
    personal_account,
    manager,
):
    """Criteri 5. Des de la zona de socis no es diu on és l'administració."""
    old = "calendari-administracio/"
    response = login_as(personal_account, AREA_PERSONAL).get(reverse("previews:index") + old)
    assert response.status_code == 404
    response = login_as(manager, AREA_ADMIN).get(reverse("administration:previews:index") + old)
    assert response.status_code == 302
    assert response["Location"] == reverse("administration:activity_calendar")
