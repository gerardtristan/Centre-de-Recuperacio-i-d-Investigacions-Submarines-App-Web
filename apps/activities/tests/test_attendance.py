"""Passar llista i incidències (T-M02-16; P-M02-E; RN-M02-17; CA-M02-16 i CA-M02-17; AC9; C3).
Només dades inventades.
"""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404

from apps.activities import attendance, enrolment, permissions, sessions, waitlist
from apps.activities.models import Activity, Attendance, Enrolment, Incident, Session
from apps.core.models import AppendOnlyError, AuditEntry
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import (
    BEFORE_DEADLINE,
    a_member,
    an_open_course,
    an_open_outing,
    at,
    pay,
)

pytestmark = pytest.mark.django_db

S = Enrolment.Status
NOW = BEFORE_DEADLINE
DAY = datetime.date(2027, 6, 14)  # el dia de la primera sessió i de la sortida
BEFORE = datetime.date(2027, 6, 13)


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin("courses_manager")


def confirmed(activity, first="Alumna"):
    account = a_member(first)
    row = enrolment.enrol(activity, account.person, channel="account", actor=account, now=NOW)
    pay(row.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": row.charge_id})
    row.refresh_from_db()
    return row


def pending(activity, first="Pendent"):
    account = a_member(first)
    return enrolment.enrol(activity, account.person, channel="account", actor=account, now=NOW)


@pytest.fixture
def course(manager, make_admin):  # noqa: F811
    """Un curs amb dues sessions: la primera la fa l'instructor `own`; la segona, `other`."""
    own, other = make_admin("instructor"), make_admin("instructor")
    activity = an_open_course(manager)
    first = sessions.add_session(
        activity,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=at(2027, 6, 14, 9),
        ends_at=at(2027, 6, 14, 11),
        instructors=[own.person],
    )
    second = sessions.add_session(
        activity,
        by=manager,
        kind=Session.Kind.SEA,
        starts_at=at(2027, 6, 15, 9),
        ends_at=at(2027, 6, 15, 12),
        instructors=[other.person],
    )
    student = confirmed(activity)
    unpaid = pending(activity)
    return type(
        "Course",
        (),
        {
            "activity": activity,
            "first": first,
            "second": second,
            "own": own,
            "other": other,
            "student": student,
            "unpaid": unpaid,
        },
    )


# --- La llista -----------------------------------------------------------------------------------


def test_the_instructor_sees_only_the_confirmed_students_with_the_c3_fields(course):
    roll = attendance.roll(course.activity, course.first, viewer=course.own, today=DAY)

    assert roll.can_record and [row.name for row in roll.rows] == ["Alumna Prova"]
    row = roll.rows[0]
    assert (row.present, row.licence_valid, row.certifications) == (None, False, ())
    assert roll.unpaid == ()  # l'instructor no veu qui no ha pagat
    assert set(row.__dataclass_fields__) == {
        "enrolment_id",
        "name",
        "certifications",
        "licence_valid",
        "present",
        "unpaid",
    }


def test_the_manager_also_sees_who_has_not_paid(course, manager):
    roll = attendance.roll(course.activity, course.first, viewer=manager, today=DAY)

    assert [row.name for row in roll.rows] == ["Alumna Prova"]
    assert [row.name for row in roll.unpaid] == ["Pendent Prova"]  # P-M02-E pas 4
    assert (roll.present, roll.unmarked) == (0, 1)


def test_ca_m02_16_an_instructor_cannot_open_another_instructors_session(course):
    with pytest.raises(Http404):
        attendance.roll(course.activity, course.second, viewer=course.own, today=DAY)
    with pytest.raises(Http404):
        attendance.mark(course.student, course.second, present=True, by=course.own, today=DAY)

    entries = AuditEntry.objects.filter(action=permissions.OUT_OF_SCOPE)
    assert entries.count() == 2
    assert all(entry.actor_account == course.own for entry in entries)
    assert {entry.target_id for entry in entries} == {str(course.second.pk)}
    assert not Attendance.objects.exists()


def test_a_session_only_belongs_to_its_course(course, manager):
    other = an_open_course(manager)
    with pytest.raises(Http404):
        attendance.roll(other, course.first, viewer=manager, today=DAY)
    with pytest.raises(Http404):  # un curs sempre es passa per sessió
        attendance.roll(course.activity, None, viewer=manager, today=DAY)


# --- Marcar (CA-M02-17: idempotent) --------------------------------------------------------------


def test_marking_is_idempotent_and_a_correction_keeps_the_old_value(course):
    own = course.own

    first = attendance.mark(course.student, course.first, present=True, by=own, today=DAY)
    again = attendance.mark(course.student, course.first, present=True, by=own, today=DAY)

    assert first.pk == again.pk and Attendance.objects.count() == 1
    assert AuditEntry.objects.filter(action=attendance.MARKED).count() == 1  # cap duplicat

    attendance.mark(course.student, course.first, present=False, by=own, today=DAY)

    mark = Attendance.objects.get()
    assert mark.present is False and mark.recorded_by == own
    correction = AuditEntry.objects.filter(action=attendance.MARKED).latest("id")
    assert (correction.old_value, correction.new_value) == (True, False)
    roll = attendance.roll(course.activity, course.first, viewer=own, today=DAY)
    assert roll.rows[0].present is False and (roll.present, roll.unmarked) == (0, 0)


def test_the_marks_of_each_session_are_separate(course, manager):
    attendance.mark(course.student, course.first, present=True, by=manager, today=DAY)
    attendance.mark(
        course.student, course.second, present=False, by=manager, today=DAY + datetime.timedelta(1)
    )
    assert Attendance.objects.count() == 2
    assert Attendance.objects.get(session=course.first).present is True
    assert Attendance.objects.get(session=course.second).present is False


def test_nobody_is_marked_before_the_day_or_without_a_confirmed_enrolment(course, manager):
    with pytest.raises(ValidationError, match="Encara no"):
        attendance.mark(course.student, course.first, present=True, by=manager, today=BEFORE)
    with pytest.raises(ValidationError, match="confirmada"):
        attendance.mark(course.unpaid, course.first, present=True, by=manager, today=DAY)
    with pytest.raises(ValidationError):
        attendance.mark(course.student, course.first, present="si", by=manager, today=DAY)
    roll = attendance.roll(course.activity, course.first, viewer=manager, today=BEFORE)
    assert not roll.can_record
    assert not Attendance.objects.exists()


def test_a_cancelled_session_or_activity_takes_no_roll(course, manager):
    sessions.cancel_session(course.first, by=manager, reason="Motiu inventat")
    course.first.refresh_from_db()
    with pytest.raises(ValidationError, match="cancel·lada"):
        attendance.mark(course.student, course.first, present=True, by=manager, today=DAY)
    Activity.objects.filter(pk=course.activity.pk).update(
        status="cancelled", cancellation_reason="Motiu inventat"
    )
    course.student.refresh_from_db()
    with pytest.raises(ValidationError):
        attendance.mark(course.student, course.second, present=True, by=manager, today=DAY)


def test_an_outing_has_one_roll_for_the_day_and_instructors_do_not_take_it(
    manager,
    make_admin,  # noqa: F811
):
    outing = an_open_outing(manager)
    row = confirmed(outing)

    with pytest.raises(Http404):
        attendance.roll(outing, viewer=make_admin("instructor"), today=DAY)
    mark = attendance.mark(row, present=True, by=manager, today=DAY)

    assert mark.session is None and mark.present is True
    assert attendance.roll(outing, viewer=manager, today=DAY).present == 1
    with pytest.raises(IntegrityError), transaction.atomic():
        Attendance.objects.create(
            enrolment=row, session=None, present=False, recorded_by=manager, recorded_at=NOW
        )


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        ("courses_manager", True),
        ("president", True),
        ("administrator", True),
        ("treasurer", False),  # gestiona activitats, però no passa llista (CA-M02-35)
        ("secretary", False),
        ("board", False),
        ("equipment_manager", False),
    ],
)
def test_ac9_who_takes_the_roll_of_any_activity(make_admin, manager, role, allowed):  # noqa: F811
    outing = an_open_outing(manager)
    row = confirmed(outing)
    by = make_admin(role)

    if allowed:
        assert attendance.mark(row, present=True, by=by, today=DAY).present is True
    else:
        with pytest.raises(Http404):
            attendance.mark(row, present=True, by=by, today=DAY)
        with pytest.raises(Http404):
            attendance.roll(outing, viewer=by, today=DAY)
        assert not Attendance.objects.exists()


def test_ca_m02_35_a_treasurer_who_teaches_the_session_is_still_out(course, make_admin):  # noqa: F811
    """El tresorer no té AC9: no passa llista encara que consti com a instructor (CA-M02-35 parla
    de «tret que faci classe», que val per a qui té el permís amb l'abast «les seves sessions»)."""
    treasurer = make_admin("treasurer")
    Session.instructors.through.objects.create(
        session_id=course.first.pk, person_id=treasurer.person_id
    )
    assert not permissions.can(treasurer, permissions.ATTENDANCE, course.first)
    with pytest.raises(Http404):
        attendance.mark(course.student, course.first, present=True, by=treasurer, today=DAY)


# --- Incidències (RN-M02-17) ---------------------------------------------------------------------


def test_incidents_are_operational_notes_that_can_only_be_added(course):
    own = course.own

    incident = attendance.add_incident(
        course.activity,
        by=own,
        kind=Incident.Kind.DELAY,
        description="  Hem començat vint minuts tard (dada inventada).  ",
        session=course.first,
    )

    assert incident.description == "Hem començat vint minuts tard (dada inventada)."
    assert (incident.session, incident.recorded_by) == (course.first, own)
    assert AuditEntry.objects.get(action=attendance.INCIDENT_ADDED).target_id == str(incident.pk)
    listed = attendance.incidents(course.activity, course.first, viewer=own)
    assert list(listed) == [incident]
    incident.description = "Canviada"
    with pytest.raises(AppendOnlyError):
        incident.save()
    with pytest.raises(AppendOnlyError):
        incident.delete()


def test_an_incident_needs_a_known_kind_and_a_short_text(course, manager):
    for kind, text in (("salut", "Text inventat"), ("delay", "  "), ("delay", "x" * 1001)):
        with pytest.raises(ValidationError):
            attendance.add_incident(course.activity, by=manager, kind=kind, description=text)
    assert not Incident.objects.exists()


def test_incidents_follow_the_same_scope_as_the_roll(course):
    with pytest.raises(Http404):
        attendance.add_incident(
            course.activity,
            by=course.own,
            kind="weather",
            description="Text inventat",
            session=course.second,
        )
    with pytest.raises(Http404):
        attendance.incidents(course.activity, course.second, viewer=course.own)
    assert not Incident.objects.exists()


def test_no_field_of_the_attendance_models_is_about_health():
    """CA-M02-25: cap camp de dades de salut."""
    names = {f.name for model in (Attendance, Incident) for f in model._meta.get_fields()}
    assert not {name for name in names if "health" in name or "medical" in name or "salut" in name}
    assert set(Incident.Kind.values) == {"delay", "boat", "equipment", "weather", "other"}


# --- Les sessions de l'instructor i `attendance_for` ---------------------------------------------


def test_my_sessions_lists_only_where_the_instructor_teaches(course):
    assert list(attendance.my_sessions(course.own)) == [course.first]
    assert list(attendance.my_sessions(course.other)) == [course.second]
    assert list(attendance.my_sessions(course.own, since=datetime.date(2027, 6, 15))) == []
    assert list(attendance.sessions_to_roll(course.activity, viewer=course.own)) == [course.first]


def test_attendance_for_lists_what_the_person_attended_with_the_dates(course, manager):
    attendance.mark(course.student, course.first, present=True, by=manager, today=DAY)
    attendance.mark(
        course.student, course.second, present=False, by=manager, today=DAY + datetime.timedelta(1)
    )
    outing = an_open_outing(manager)
    account = course.student.person.accounts.get(kind="personal")
    row = enrolment.enrol(outing, account.person, channel="account", actor=account, now=NOW)
    pay(row.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": row.charge_id})
    row.refresh_from_db()
    attendance.mark(row, present=True, by=manager, today=DAY)

    found = attendance.attendance_for(account.person)

    assert [(item["activity"], item["dates"]) for item in found] == [
        (course.activity, [DAY]),
        (outing, [outing.starts_on]),
    ]
    assert attendance.attendance_for(course.unpaid.person) == []
