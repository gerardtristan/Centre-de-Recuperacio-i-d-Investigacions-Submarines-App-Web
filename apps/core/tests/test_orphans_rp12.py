"""Responsables orfes (T-RP-02b; RN-RP-12, CA-RP-11): la llista «Sense responsable» es calcula,
no es reassigna res sol, i només l'obre l'administrador (M3). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN
from apps.activities import sessions
from apps.activities.models import Activity, Session
from apps.activities.tests.conftest import instructors_in_warn_mode  # noqa: F401 (fixture)
from apps.activities.tests.helpers import a_course, a_place, moment
from apps.core import orphans, roles
from apps.core.models import Department, Role
from apps.grants import services as grants
from apps.grants.models import GrantApplication, GrantCall

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.usefixtures("instructors_in_warn_mode", "january_2027"),
]
R = Role.Code


def listed(kind=None):
    return {row["title"] for row in orphans.orphans() if kind is None or row["kind"] == kind}


def a_session(course, by, day, *instructors):
    return sessions.add_session(
        course,
        by=by,
        kind=Session.Kind.SEA,
        starts_at=moment(2027, 6, day, 9),
        ends_at=moment(2027, 6, day, 11),
        place=a_place(by),
        instructors=[account.person for account in instructors],
    )


def an_application(by, responsible):
    call = GrantCall.objects.create(
        body="Diputació Inventada", name=f"Medi marí {responsible.pk}", created_by=by
    )
    return grants.create_application(
        call,
        responsible=responsible,
        department=Department.objects.get(name="General"),
        by=by,
    )


@pytest.fixture
def admin(make_admin):
    return make_admin(R.ADMINISTRATOR)


def test_ca_rp_11_losing_the_only_role_keeps_the_account_and_lists_its_activities(
    admin, make_admin, login_as
):
    manager = make_admin(R.COURSES_MANAGER)
    course = a_course(admin, title="Curs del gestor", responsible=manager.person)
    theirs = login_as(manager, AREA_ADMIN)
    assert theirs.get(reverse("administration:home")).status_code == 200
    assert "Curs del gestor" not in listed()

    roles.remove_role(manager, R.COURSES_MANAGER, by=admin, note="Plega (inventat).")

    manager.refresh_from_db()
    assert manager.status == Account.Status.ACTIVE  # el compte continua actiu
    assert theirs.get(reverse("administration:home")).status_code in (302, 401)  # sessions
    assert "Curs del gestor" in listed("Activitat")
    course.refresh_from_db()
    assert course.responsible == manager.person  # RN-RP-12: no es reassigna sol


def test_rn_rp_12_activity_with_a_valid_responsible_does_not_appear(admin, make_admin):
    keeps = make_admin(R.COURSES_MANAGER, R.SECRETARY)
    a_course(admin, title="Curs amb responsable", responsible=keeps.person)
    roles.remove_role(keeps, R.SECRETARY, by=admin, note="Canvi (inventat).")
    assert "Curs amb responsable" not in listed()


def test_rn_rp_12_finished_or_cancelled_activities_do_not_appear(admin, make_admin):
    # P-801 (D2): només les editables, on encara es pot canviar el responsable.
    gone = make_admin(R.COURSES_MANAGER)
    for status in (Activity.Status.DONE, Activity.Status.CLOSED, Activity.Status.CANCELLED):
        course = a_course(admin, title=f"Curs {status}", responsible=gone.person)
        Activity.objects.filter(pk=course.pk).update(status=status, cancellation_reason="Inventat")
    roles.remove_role(gone, R.COURSES_MANAGER, by=admin, note="Plega (inventat).")
    assert not listed("Activitat")


def test_rn_rp_12_session_whose_instructor_loses_the_role(admin, make_admin):
    course = a_course(admin, title="Curs amb mar", responsible=admin.person)
    i1, i2 = make_admin(R.INSTRUCTOR), make_admin(R.INSTRUCTOR)
    a_session(course, admin, 14, i1)
    a_session(course, admin, 15, i1, i2)
    cancelled = a_session(course, admin, 16, i1)
    Session.objects.filter(pk=cancelled.pk).update(cancelled=True, cancellation_reason="Inventat")
    assert not listed("Sessió")

    roles.remove_role(i1, R.INSTRUCTOR, by=admin, note="Plega (inventat).")

    # Amb l'hora local: la compartida té l'altre instructor i la cancel·lada no hi surt.
    assert listed("Sessió") == {"Curs amb mar (14/06/2027 09:00)"}


def test_rn_rp_12_grant_application_whose_responsible_loses_the_role(admin, make_admin):
    treasurer, board = make_admin(R.TREASURER), make_admin(R.BOARD)
    live = an_application(treasurer, treasurer.person)
    closed = an_application(treasurer, treasurer.person)
    GrantApplication.objects.filter(pk=closed.pk).update(status=GrantApplication.Status.CLOSED)
    other = an_application(treasurer, board.person)

    roles.remove_role(treasurer, R.TREASURER, by=admin, note="Plega (inventat).")

    assert listed("Sol·licitud d'ajut") == {str(live.call)}  # la tancada no; la de la junta, té rol
    assert str(other.call) not in listed()
    live.refresh_from_db()
    assert live.responsible == treasurer.person


class TestScreen:
    URL = "administration:orphans"

    def test_the_administrator_sees_each_object_linked_to_its_page(
        self, admin, make_admin, login_as
    ):
        gone = make_admin(R.COURSES_MANAGER)
        course = a_course(admin, title="Curs orfe inventat", responsible=gone.person)
        roles.remove_role(gone, R.COURSES_MANAGER, by=admin, note="Plega (inventat).")
        response = login_as(admin, AREA_ADMIN).get(reverse(self.URL))
        assert response.status_code == 200
        assert "no-cache" in response["Cache-Control"]
        html = response.content.decode()
        assert "1 objecte sense responsable" in html
        assert reverse("administration:activity_edit", args=[course.pk]) in html

    def test_empty_state(self, admin, login_as):
        html = login_as(admin, AREA_ADMIN).get(reverse(self.URL)).content.decode()
        assert "Cap objecte sense responsable" in html

    @pytest.mark.parametrize("role", [code for code in R.values if code != R.ADMINISTRATOR])
    def test_every_other_role_gets_not_found(self, make_admin, login_as, role):
        # M3 és protegit i exclusiu de l'administrador: el President tampoc.
        session = login_as(make_admin(role), AREA_ADMIN)
        assert session.get(reverse(self.URL)).status_code == 404

    def test_read_only(self, admin, login_as):
        assert login_as(admin, AREA_ADMIN).post(reverse(self.URL)).status_code == 405
