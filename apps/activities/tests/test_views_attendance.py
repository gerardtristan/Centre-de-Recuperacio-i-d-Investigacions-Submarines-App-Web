"""Pantalles de passar llista i incidències (T-M02-16; AC9; C3; CA-M02-16 i CA-M02-17). Accés
directe a cada adreça, amb permís i sense. Només dades inventades.
"""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.activities import enrolment, permissions, sessions, waitlist
from apps.activities.models import Activity, Attendance, Incident, Session
from apps.core.models import AuditEntry
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import (
    BEFORE_DEADLINE,
    a_member,
    an_open_course,
    an_open_outing,
    at,
    client_for,
    pay,
)

pytestmark = pytest.mark.django_db

NOW = BEFORE_DEADLINE
HTMX = {"HTTP_HX_REQUEST": "true"}


def page(response):
    return main_of(response.content.decode())


def confirmed(activity, first="Alumna"):
    account = a_member(first)
    row = enrolment.enrol(activity, account.person, channel="account", actor=account, now=NOW)
    pay(row.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": row.charge_id})
    row.refresh_from_db()
    return row


def happening_today(activity):
    """Posa l'activitat i les seves sessions a avui: les vistes miren l'hora real."""
    today = timezone.localdate()
    Activity.objects.filter(pk=activity.pk).update(starts_on=today, ends_on=today)
    start = timezone.now() - datetime.timedelta(hours=2)
    for index, session in enumerate(activity.sessions.order_by("starts_at")):
        Session.objects.filter(pk=session.pk).update(
            starts_at=start + datetime.timedelta(minutes=index),
            ends_at=start + datetime.timedelta(hours=1, minutes=index),
        )
    activity.refresh_from_db()
    return activity


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin("courses_manager")


@pytest.fixture
def course(manager, make_admin):  # noqa: F811
    own, other = make_admin("instructor"), make_admin("instructor")
    activity = an_open_course(manager, title="Curs inventat de llista")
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
    account = a_member("Pendent")
    enrolment.enrol(activity, account.person, channel="account", actor=account, now=NOW)
    happening_today(activity)
    first.refresh_from_db()
    second.refresh_from_db()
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
        },
    )


def roll_url(course, session):
    return reverse("administration:activity_roll", args=[course.activity.pk]) + (
        f"?sessio={session.pk}"
    )


def mark_data(course, session, present="1"):
    return {"inscripcio": str(course.student.pk), "sessio": str(session.pk), "present": present}


# --- L'instructor: les seves sessions -------------------------------------------------------------


def test_the_instructor_finds_the_own_sessions_and_takes_the_roll(course):
    client = client_for(course.own)
    mark = reverse("administration:attendance_mark", args=[course.activity.pk])

    home = client.get(reverse("administration:home")).content.decode()
    assert reverse("administration:my_sessions") in home
    listed = page(client.get(reverse("administration:my_sessions")))
    assert "Curs inventat de llista" in listed
    assert f"?sessio={course.first.pk}" in listed and f"?sessio={course.second.pk}" not in listed

    shown = page(client.get(roll_url(course, course.first)))
    assert "Alumna Prova" in shown and "Sense marcar" in shown
    for hidden in ("Pendent Prova", "Pendents de pagament", "example.org", "45,00"):
        assert hidden not in shown, hidden

    response = client.post(mark, mark_data(course, course.first))
    assert response.status_code == 303
    assert response["Location"] == roll_url(course, course.first)
    assert Attendance.objects.get().present is True
    assert "Presents: 1 de 1" in page(client.get(roll_url(course, course.first)))


def test_ca_m02_17_a_resent_mark_changes_nothing_and_htmx_gets_the_row(course):
    client = client_for(course.own)
    mark = reverse("administration:attendance_mark", args=[course.activity.pk])

    first = client.post(mark, mark_data(course, course.first), **HTMX)
    again = client.post(mark, mark_data(course, course.first), **HTMX)  # el mòbil la reenvia

    html = first.content.decode()
    assert first.status_code == again.status_code == 200
    assert f'id="fila-{course.student.pk}"' in html and "<html" not in html
    assert 'id="llista-resum"' in html and "Presents: 1 de 1" in html  # resum fora de banda
    assert Attendance.objects.count() == 1
    assert AuditEntry.objects.filter(action="activities.attendance.marked").count() == 1

    corrected = client.post(mark, mark_data(course, course.first, "0"), **HTMX)
    assert "No hi és" in corrected.content.decode()
    assert Attendance.objects.get().present is False


def test_ca_m02_16_another_instructors_session_is_not_found_and_logged(course):
    client = client_for(course.own)
    mark = reverse("administration:attendance_mark", args=[course.activity.pk])

    assert client.get(roll_url(course, course.second)).status_code == 404
    assert client.post(mark, mark_data(course, course.second)).status_code == 404
    data = {"sessio": str(course.second.pk), "kind": "delay", "description": "Text inventat"}
    assert client.post(roll_url(course, course.second), data).status_code == 404

    entries = AuditEntry.objects.filter(action=permissions.OUT_OF_SCOPE)
    assert entries.count() == 3 and {e.target_id for e in entries} == {str(course.second.pk)}
    assert not Attendance.objects.exists() and not Incident.objects.exists()
    # La llista de sessions del curs només li ensenya la seva.
    listed = page(client.get(reverse("administration:activity_roll", args=[course.activity.pk])))
    assert f"?sessio={course.first.pk}" in listed and f"?sessio={course.second.pk}" not in listed


def test_a_session_of_another_activity_or_a_strange_value_is_not_found(course, manager):
    other = an_open_course(manager)
    client = client_for(manager)
    url = reverse("administration:activity_roll", args=[other.pk])

    assert client.get(f"{url}?sessio={course.first.pk}").status_code == 404
    assert client.get(f"{url}?sessio=abc").status_code == 404
    mark = reverse("administration:attendance_mark", args=[other.pk])
    assert client.post(mark, mark_data(course, course.first)).status_code == 404
    assert not Attendance.objects.exists()


# --- El responsable ------------------------------------------------------------------------------


def test_the_manager_sees_who_has_not_paid_and_cannot_mark_them(course, manager):
    client = client_for(manager)

    sheet = page(client.get(reverse("administration:activity_detail", args=[course.activity.pk])))
    assert reverse("administration:activity_roll", args=[course.activity.pk]) in sheet
    shown = page(client.get(roll_url(course, course.second)))
    assert "Pendents de pagament" in shown and "Pendent Prova" in shown

    unpaid = course.activity.enrolments.get(status="pending_payment")
    mark = reverse("administration:attendance_mark", args=[course.activity.pk])
    data = {"inscripcio": str(unpaid.pk), "sessio": str(course.second.pk), "present": "1"}
    response = client.post(mark, data, follow=True)
    assert "confirmada" in response.content.decode()
    assert not Attendance.objects.exists()


def test_the_roll_of_an_outing_is_for_the_day_and_not_for_instructors(manager, make_admin):  # noqa: F811
    outing = an_open_outing(manager, title="Sortida inventada de llista")
    row = confirmed(outing)
    happening_today(outing)
    url = reverse("administration:activity_roll", args=[outing.pk])
    mark = reverse("administration:attendance_mark", args=[outing.pk])

    assert "Alumna Prova" in page(client_for(manager).get(url))
    response = client_for(manager).post(mark, {"inscripcio": str(row.pk), "present": "1"})
    assert response.status_code == 303 and response["Location"] == url
    assert Attendance.objects.get().session is None

    teacher = client_for(make_admin("instructor"))
    assert teacher.get(url).status_code == 404
    assert teacher.post(mark, {"inscripcio": str(row.pk), "present": "0"}).status_code == 404
    assert Attendance.objects.get().present is True


def test_before_the_day_the_roll_is_shown_but_cannot_be_recorded(manager):
    outing = an_open_outing(manager)  # el 2027: encara no ha arribat
    row = confirmed(outing)
    client = client_for(manager)

    shown = page(client.get(reverse("administration:activity_roll", args=[outing.pk])))
    assert "Encara no es pot passar llista" in shown and 'name="present"' not in shown
    mark = reverse("administration:attendance_mark", args=[outing.pk])
    response = client.post(mark, {"inscripcio": str(row.pk), "present": "1"}, follow=True)
    assert "Encara no es pot passar llista" in response.content.decode()
    assert not Attendance.objects.exists()


# --- Incidències (RN-M02-17) ---------------------------------------------------------------------


def test_an_incident_is_added_from_the_roll_and_the_form_warns_about_health_data(course):
    client = client_for(course.own)
    url = roll_url(course, course.first)

    shown = page(client.get(url))
    assert "Sense dades de salut" in shown and "Cap incidència registrada." in shown
    data = {"sessio": str(course.first.pk), "kind": "delay", "description": ""}
    assert client.post(url, data).status_code == 200
    assert not Incident.objects.exists()

    data["description"] = "Hem començat vint minuts tard (dada inventada)."
    response = client.post(url, data)

    assert response.status_code == 303 and response["Location"] == url
    incident = Incident.objects.get()
    assert (incident.session, incident.kind, incident.recorded_by) == (
        course.first,
        "delay",
        course.own,
    )
    assert "Hem començat vint minuts tard" in page(client.get(url))


# --- Qui no té AC9 -------------------------------------------------------------------------------


@pytest.mark.parametrize("role", ["secretary", "treasurer", "board", "equipment_manager"])
def test_without_ac9_nothing_of_the_roll_opens(course, make_admin, role):  # noqa: F811
    client = client_for(make_admin(role))
    mark = reverse("administration:attendance_mark", args=[course.activity.pk])

    assert client.get(reverse("administration:my_sessions")).status_code == 404
    assert client.get(roll_url(course, course.first)).status_code == 404
    assert client.post(mark, mark_data(course, course.first)).status_code == 404
    assert not Attendance.objects.exists()
    assert (
        reverse("administration:my_sessions")
        not in client.get(reverse("administration:home")).content.decode()
    )
