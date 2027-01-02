# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-029 (MAN-33 i MAN-21): els comptadors del 02 per a la cua de feina de l'Inici i els filtres
de les llistes on porten. Cada xifra és el nombre de files de la llista filtrada; sense el permís de
la pantalla, 0. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import attendance, closing, permissions, reinforcement
from apps.activities.models import Activity, Attendance, Enrolment, ReinforcementRequest, Session
from apps.core.models import Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import a_course, a_member, an_outing
from .test_attendance import a_session, enrolled, manager, opened  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
ACTIVITIES = reverse("administration:activities")
COURSES = reverse("administration:courses")
REINFORCEMENTS = reverse("administration:reinforcements")  # ENC-143: abans, un filtre
SESSIONS = reverse("administration:attendance_sessions")


def listed(client, *addresses):
    """Quantes files diuen, entre totes, les llistes d'aquestes adreces."""
    return sum(client.get(url).context["listing"].page.paginator.count for url in addresses)


def to_close(account):
    """Cursos i activitats: dues línies de la cua des de MAN-91 (ENC-184)."""
    return sum(closing.to_close_count(account, kind) for kind in Activity.Kind)


# --- Activitats fetes i no tancades ---------------------------------------------------------------


def test_done_activities_are_the_rows_of_the_list(login_as, manager):
    client = login_as(manager, AREA_ADMIN)
    done = [url + "?estat=done" for url in (COURSES, ACTIVITIES)]  # dos llistats (ENC-143)
    assert to_close(manager) == listed(client, *done) == 0
    opened(a_course(manager), Activity.Status.DONE)
    opened(an_outing(manager), Activity.Status.DONE)
    opened(an_outing(manager), Activity.Status.CLOSED)
    opened(a_course(manager), Activity.Status.IN_PROGRESS)
    assert to_close(manager) == listed(client, *done) == 2


def test_without_ac7_there_is_nothing_to_close(manager, make_admin):
    opened(a_course(manager), Activity.Status.DONE)
    assert to_close(make_admin(R.INSTRUCTOR)) == 0
    assert to_close(a_member("Pau")) == 0


# --- Reforç per resoldre --------------------------------------------------------------------------


def propose(activity, by, name, status="proposed"):
    return ReinforcementRequest.objects.create(
        enrolment=enrolled(activity, name), proposed_by=by, classes=1, status=status,
        reason="Repetir la flotabilitat (inventat).",
        decision_reason="Motiu inventat." if status == "rejected" else "",
    )  # fmt: skip


def test_courses_with_a_proposal_are_the_rows_of_the_list(login_as, manager, make_admin):
    client, teacher = login_as(manager, AREA_ADMIN), make_admin(R.INSTRUCTOR)
    assert reinforcement.to_decide_count(manager) == listed(client, REINFORCEMENTS) == 0
    course = opened(a_course(manager), Activity.Status.DONE)
    propose(course, teacher, "Ada")
    propose(course, teacher, "Bru")  # el mateix curs: una sola fila
    propose(opened(a_course(manager)), teacher, "Cir", status="rejected")
    assert reinforcement.to_decide_count(manager) == listed(client, REINFORCEMENTS) == 1
    html = main_of(client.get(REINFORCEMENTS).content.decode())
    assert reverse("administration:reinforcement_list", args=[course.pk]) in html


def test_without_ac11_the_list_is_not_found_and_the_count_is_zero(login_as, manager, make_admin):
    propose(opened(a_course(manager)), make_admin(R.INSTRUCTOR), "Ada")
    RolePermission.objects.filter(
        role__code=R.COURSES_MANAGER, permission_code=permissions.REINFORCEMENT_DECIDE
    ).delete()
    assert login_as(manager, AREA_ADMIN).get(REINFORCEMENTS).status_code == 404
    assert reinforcement.to_decide_count(manager) == 0


# --- Sessions passades sense llista ---------------------------------------------------------------


@pytest.fixture
def past(manager, make_admin):
    """Un curs amb una sessió de fa tres dies de `own` i una altra d'`other`."""
    own, other = make_admin(R.INSTRUCTOR), make_admin(R.INSTRUCTOR)
    day = timezone.localdate() - datetime.timedelta(days=3)
    activity = opened(a_course(manager))
    first = a_session(manager, activity, day, own.person)
    second = a_session(manager, activity, day, other.person)
    student = enrolled(activity)
    return type("Past", (), locals())


def sessions_listed(client):
    items = client.get(SESSIONS + "?estat=sense-llista").context["items"]
    return [item["session"] for item in items]


def test_the_instructor_counts_only_their_past_sessions_without_a_roll(login_as, past, manager):
    client = login_as(past.own, AREA_ADMIN)
    assert sessions_listed(client) == [past.first]
    assert attendance.unrecorded_count(past.own) == 1
    # Amb AC9 de totes, la llista les porta totes i la línia de l'Inici, només les seves (MAN-91).
    assert len(attendance.unrecorded_sessions(manager)) == 2
    assert attendance.unrecorded_count(manager) == 0
    page = main_of(client.get(SESSIONS).content.decode())
    assert "?estat=sense-llista" in page  # la sessió passada, només al filtre
    attendance.mark(past.student, past.first, present=False, by=past.own)
    assert sessions_listed(client) == [] and attendance.unrecorded_count(past.own) == 0


@pytest.mark.parametrize("case", ["future", "cancelled", "nobody", "closed"])
def test_a_session_nobody_can_record_does_not_count(past, case):
    if case == "future":
        start = timezone.now() + datetime.timedelta(days=1)
        Session.objects.update(starts_at=start, ends_at=start + datetime.timedelta(hours=1))
    elif case == "cancelled":
        Session.objects.update(cancelled=True, cancellation_reason="Vent")
    elif case == "nobody":
        Enrolment.objects.update(status=Enrolment.Status.PENDING_PAYMENT)
    else:
        opened(past.activity, Activity.Status.CLOSED)
    assert attendance.unrecorded_count(past.own) == 0
    assert not Attendance.objects.exists()


def test_without_ac9_there_is_no_roll_to_take(past, make_admin):
    assert attendance.unrecorded_count(make_admin(R.SECRETARY)) == 0
    assert attendance.unrecorded_count(a_member("Pau")) == 0
