# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""MAN-91 (ENC-184): «Per fer ara» del responsable de cursos i de l'instructor. Cada xifra és el
nombre de files de la pantalla on porta, ja filtrada, i només del que el compte pot veure.
També, l'ajust dels dies propers (VC-99) i la seva migració. Només dades inventades."""

import datetime
from importlib import import_module

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.accounts import work_queue
from apps.accounts.security import AREA_ADMIN
from apps.accounts.tests.test_work_queue import home, queue
from apps.activities import attendance, attention, catalogue, filings, permissions
from apps.activities.models import (
    Activity,
    Attendance,
    CertificationAgency,
    Enrolment,
    EnvironmentalResult,
    InstructorAvailability,
    PracticeAssessment,
    ReinforcementRequest,
    Session,
)
from apps.activities.tests.helpers import a_course, a_member, an_outing
from apps.activities.tests.test_attendance import (  # noqa: F401 (fixture)
    a_session,
    enrolled,
    manager,
    opened,
)
from apps.activities.tests.test_environment import env_outing
from apps.activities.tests.test_filings import padi_cert
from apps.core import business_settings
from apps.core.models import PermissionMatrixVersion, Role, RolePermission, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R, A, E = Role.Code, Activity.Status, Enrolment.Status
KIND = {"course": a_course, "activity": an_outing}


def day(days):
    return timezone.localdate() + datetime.timedelta(days=days)


def at(activity, days):
    """Mou l'activitat: els helpers la fan el juny del 2027."""
    Activity.objects.filter(pk=activity.pk).update(
        starts_on=day(days), ends_on=day(days + 1), registration_closes_at=timezone.now()
    )
    activity.refresh_from_db()
    return activity


# --- Un cas per font, amb el que no hi ha de comptar ----------------------------------------------


def review(make, by, _teacher):
    activity = opened(make(by), A.OPEN)
    enrolled(activity, "Ada")
    enrolled(activity, "Bru")  # la mateixa activitat: una sola fila
    accepted = enrolled(opened(make(by), A.OPEN), "Cir")
    Enrolment.objects.filter(activity__in=(activity, accepted.activity)).update(
        requirements_warning="Falta el nivell."
    )
    Enrolment.objects.filter(pk=accepted.pk).update(
        requirements_accepted_at=timezone.now(),
        requirements_accepted_by=by,
        requirements_accepted_reason="Motiu inventat.",
    )


def waiting(make, by, _teacher):
    for places, days, first in ((2, 10, "Ada"), (1, 10, "Bru"), (2, 0, "Cir")):
        activity = at(opened(make(by, max_places=places), A.REGISTRATION_CLOSED), days)
        enrolled(activity, first)
        enrolled(activity, first + "na", E.WAITLISTED)


def short(make, by, teacher):
    for teachers, days in (((), 5), ((teacher.person,), 5), ((), -5)):
        session = a_session(by, opened(make(by)), day(days), *teachers)
        Session.objects.filter(pk=session.pk).update(instructors_needed=1)


def to_close(make, by, _teacher):
    opened(make(by), A.DONE)
    opened(make(by), A.CLOSED)


def reinforcements(by, teacher):
    for status in ("proposed", "rejected"):
        ReinforcementRequest.objects.create(
            enrolment=enrolled(opened(a_course(by), A.DONE)), proposed_by=teacher, classes=1,
            status=status, reason="Repetir la flotabilitat (inventat).",
            decision_reason="Motiu inventat." if status == "rejected" else "",
        )  # fmt: skip


def no_results(by, _teacher):
    env_outing(by)
    env_outing(by, status=A.OPEN)
    EnvironmentalResult.objects.create(
        activity=env_outing(by), waste_grams=10, recorded_by=by, recorded_at=timezone.now()
    )


def coming_sessions(by, teacher):
    course = opened(a_course(by), A.OPEN)
    for days in (1, 14, 15, -1):  # VC-99: 14 dies
        a_session(by, course, day(days), teacher.person)
    a_session(by, course, day(1))  # d'un altre


def no_roll(by, teacher):
    course = opened(a_course(by))
    enrolled(course)
    a_session(by, course, day(-3), teacher.person)
    a_session(by, course, day(-3))


def to_assess(by, teacher):
    """Una pràctica amb una persona per avaluar; una altra, d'un company; i una on ja està tot."""
    course = opened(a_course(by))
    ada, bru = enrolled(course, "Ada"), enrolled(course, "Bru")
    other = a_session(by, course, day(-2))
    waiting, done = (a_session(by, course, day(-2), teacher.person) for _ in range(2))
    Session.objects.update(is_practice=True)
    for session in (waiting, done, other):
        for row, present in ((ada, True), (bru, False)):  # qui no hi era no s'avalua
            Attendance.objects.create(
                enrolment=row,
                session=session,
                present=present,
                recorded_by=by,
                recorded_at=timezone.now(),
            )
    PracticeAssessment.objects.create(
        session=done,
        enrolment=ada,
        result="achieved",
        recorded_by=teacher,
        recorded_at=timezone.now(),
    )


def unsaid(by, teacher):
    course = opened(a_course(by), A.OPEN)
    for days in (3, 4):
        a_session(by, course, day(days), teacher.person)
    a_session(by, opened(a_course(by), A.DRAFT), day(3), teacher.person)  # no el veu
    InstructorAvailability.objects.create(
        person=teacher.person, can=True, starts_on=day(4), ends_on=day(4)
    )


PER_KIND = {"review": review, "waiting": waiting, "short": short, "to_close": to_close}
CASES = {
    f"{name}_{kind}": (R.COURSES_MANAGER, lambda by, teacher, m=make, f=case: f(m, by, teacher), 1)
    for name, case in PER_KIND.items()
    for kind, make in KIND.items()
} | {
    "reinforcements": (R.COURSES_MANAGER, reinforcements, 1),
    "no_results": (R.COURSES_MANAGER, no_results, 1),
    "coming_sessions": (R.INSTRUCTOR, coming_sessions, 2),
    "no_roll": (R.INSTRUCTOR, no_roll, 1),
    "to_assess": (R.INSTRUCTOR, to_assess, 1),
    "unsaid": (R.INSTRUCTOR, unsaid, 1),
}


def rows_at(client, url):
    """Quantes files ensenya la pantalla on porta la línia."""
    context = client.get(url, follow=True).context
    if "listing" in context:
        return context["listing"].page.paginator.count
    return len(context["items"] if "items" in context else context["lessons"])


@pytest.mark.parametrize("key", CASES)
def test_the_number_is_the_rows_of_the_list_it_opens(key, login_as, manager, make_admin):
    role, build, expected = CASES[key]
    teacher = make_admin(R.INSTRUCTOR)
    account = {R.COURSES_MANAGER: manager, R.INSTRUCTOR: teacher}[role]
    source = work_queue.sources()[key]
    client, url = login_as(account, AREA_ADMIN), reverse(source.route) + source.anchor
    assert source.count(account) == rows_at(client, url) == 0
    build(manager, teacher)
    assert source.count(account) == rows_at(client, url) == expected
    shown = {address: number for number, address in queue(account).values()}
    assert shown[url] == expected


def test_every_new_line_has_its_case():
    mine = work_queue.PROFILES[R.COURSES_MANAGER] + work_queue.PROFILES[R.INSTRUCTOR]
    assert set(mine) - set(CASES) == {"activity_leaves", "homologations"}  # fonts d'abans


@pytest.mark.parametrize("key", CASES)
def test_without_the_permission_the_number_is_zero(key, manager, make_admin):
    CASES[key][1](manager, make_admin(R.INSTRUCTOR))
    for account in (a_member("Pau"), make_admin(R.SECRETARY)):
        assert work_queue.sources()[key].count(account) == 0


def test_nothing_to_do_says_so_and_a_name_never_shows(manager, make_admin):
    teacher = make_admin(R.INSTRUCTOR)
    for account in (manager, teacher):
        assert "Res pendent ara." in home(account)
    no_roll(manager, teacher)
    page = home(teacher)
    assert "llista per passar" in page and "Alumna" not in page


def test_homologations_only_with_their_permission(manager):
    """Gestionar-les (AC26) no és del rol d'inici: la línia hi surt si algú l'hi dona."""
    padi = CertificationAgency.objects.get(name="PADI")
    level = catalogue.create_level(by=manager, name="OW (inventat)", rank=10, agency=padi)
    holder = a_member()
    filings.request_homologation(padi_cert(holder.person, level), by=holder)
    assert not [text for text in queue(manager) if "homologaci" in text]
    role = Role.objects.get(code=R.COURSES_MANAGER)
    RolePermission.objects.create(role=role, permission_code=permissions.FILINGS, scope="all")
    assert queue(manager)["homologació pendent"][0] == 1


def test_the_filters_of_the_course_list_are_the_ones_of_attention(login_as, manager):
    page = login_as(manager, AREA_ADMIN).get(reverse("administration:courses")).content.decode()
    for what in (attention.REVIEW, attention.WAITING, attention.SHORT):
        assert f'value="{what}"' in page


# --- VC-99: els dies propers ----------------------------------------------------------------------


def test_the_days_are_a_setting_only_the_administrator_edits(manager, make_admin):
    key, admin = business_settings.WORK_QUEUE_DAYS, make_admin(R.ADMINISTRATOR)
    setting, teacher = Setting.objects.get(key=key), make_admin(R.INSTRUCTOR)
    assert business_settings.get(key) == 14
    editors = {r for r in R.values if business_settings.can_edit(make_admin(r), setting)}
    assert editors == {R.ADMINISTRATOR}
    coming_sessions(manager, teacher)
    business_settings.change(key, 1, admin)
    assert attendance.coming_sessions(teacher).count() == 1
    business_settings.change(key, 90, admin)
    assert attendance.coming_sessions(teacher).count() == 3
    for bad in (0, 91, "14"):
        with pytest.raises(ValidationError):
            business_settings.change(key, bad, admin)


def test_the_migration_can_be_undone_and_done_again():
    migration = import_module("apps.core.migrations.0153_work_queue_days")

    def state():
        return (
            Setting.objects.filter(key=migration.KEY).count(),
            RolePermission.objects.filter(permission_code=migration.CODE).count(),
            PermissionMatrixVersion.objects.filter(note=migration.NOTE).count(),
        )

    assert state() == (1, 1, 1)
    migration.unload(django_apps, None)
    assert state() == (1, 0, 0)  # l'ajust es queda: un valor canviat té historial
    migration.load(django_apps, None)
    migration.load(django_apps, None)
    assert state() == (1, 1, 1)
