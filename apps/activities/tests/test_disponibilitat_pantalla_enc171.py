# ruff: noqa: F811
"""ENC-171 (a) (decisions 134 i 141; RN-M02-73): les pantalles de la disponibilitat i l'avís.
Només dades inventades."""

import json

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import availability
from apps.activities.forms import AvailabilityForm
from apps.activities.models import InstructorAvailability
from apps.core.models import AuditEntry, Notice, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import a_course
from .test_attendance import manager  # noqa: F401 (fixture)
from .test_calendari_enc165 import MONDAY, course, lesson, pool, staff  # noqa: F401 (fixtures)
from .test_disponibilitat_enc171 import DAY, account_of, answer, said
from .test_reassignar_enc165 import teacher

pytestmark = pytest.mark.django_db
R = Role.Code
INDEX = reverse("administration:instructor_availability")


def person_url(person):
    return reverse("administration:instructor_availability_person", args=[person.pk])


def remove_url(row):
    return reverse("administration:instructor_availability_remove", args=[row.pk])


def sent(can="si", day=MONDAY, **fields):
    return {"can": can, "starts_on": f"{day:%Y-%m-%d}", **fields}


@pytest.fixture
def enter(login_as):
    def _enter(person):
        return login_as(account_of(person), AREA_ADMIN)

    return _enter


def test_the_form_has_nowhere_to_say_why():
    fields = {"can", "starts_on", "ends_on", "weekly", "starts_at", "ends_at"}
    assert set(AvailabilityForm(own=True).fields) == fields


def test_a_reason_sent_by_hand_is_kept_nowhere(enter):
    laia = teacher("Laia")
    client = enter(laia)
    words = "Estic malalta"
    data = sent("no", motiu=words, reason=words, notes=words)
    assert client.post(person_url(laia), data).status_code == 303
    page = main_of(client.get(person_url(laia)).content.decode())
    assert words not in page and "<textarea" not in page and 'type="text"' not in page
    stored = json.dumps(
        [list(InstructorAvailability.objects.values()), list(AuditEntry.objects.values())],
        default=str,
    )
    assert words not in stored


def test_an_instructor_marks_a_day_some_hours_or_every_week(enter):
    laia = teacher("Laia")
    client = enter(laia)
    assert client.get(INDEX)["Location"] == person_url(laia)
    client.post(person_url(laia), sent())
    client.post(person_url(laia), sent("no", MONDAY + DAY, starts_at="09:00", ends_at="12:00"))
    client.post(person_url(laia), sent("si", MONDAY + 2 * DAY, weekly="on"))
    page = main_of(client.get(person_url(laia)).content.decode())
    assert "14/06/2027" in page and "Tot el dia" in page and "09:00–12:00" in page
    assert "Cada dimecres, des del 16/06/2027" in page and "Puc fer classe" in page
    assert answer(laia, 10, 11) == availability.CAN
    assert answer(laia, 11, 13, MONDAY + DAY) == availability.CANNOT
    assert answer(laia, 13, 14, MONDAY + DAY) == availability.UNSAID
    assert answer(laia, 10, 11, MONDAY + 9 * DAY) == availability.CAN
    client.post(remove_url(availability.rows_of(laia).first()))
    assert answer(laia, 10, 11) == availability.UNSAID


@pytest.mark.parametrize(
    "wrong",
    [
        {"starts_at": "10:00"},
        {"starts_at": "12:00", "ends_at": "10:00"},
        {"ends_on": "2027-06-01"},
        {"starts_on": "2026-01-01"},
        {"starts_on": ""},
        {"can": ""},
    ],
)
def test_a_wrong_form_saves_nothing(enter, wrong):
    laia = teacher("Laia")
    response = enter(laia).post(person_url(laia), sent() | wrong)
    assert response.status_code == 200 and 'role="alert"' in response.content.decode()
    assert not InstructorAvailability.objects.exists()


def test_each_instructor_only_sees_her_own(enter, client, make_admin):
    """Criteri 6: la d'un company és «no trobat», també per canviar-la i esborrar-la."""
    laia, oriol = teacher("Laia"), teacher("Oriol")
    row = said(oriol, can=False)
    mine = enter(laia)
    assert mine.get(person_url(laia)).status_code == 200
    for response in (
        mine.get(person_url(oriol)),
        mine.post(person_url(oriol), sent()),
        mine.post(remove_url(row)),
        mine.post(reverse("administration:instructor_availability_remove", args=[987654])),
    ):
        assert response.status_code == 404
    assert "Oriol" not in mine.get(INDEX, follow=True).content.decode()
    for role in (R.SECRETARY, R.BOARD, R.HISTORY_DEPARTMENT):  # ningú més, ni la llista
        other = enter(make_admin(role).person)
        assert other.get(INDEX).status_code == other.get(person_url(oriol)).status_code == 404
    client.logout()
    assert client.get(person_url(oriol)).status_code == 302
    assert availability.rows_of(oriol).count() == 1


def test_who_manages_activities_does_it_for_them(staff, make_admin):
    laia = teacher("Laia")
    assert "Laia Prova" in main_of(staff.get(INDEX).content.decode())
    assert staff.post(person_url(laia), sent("no")).status_code == 303
    assert "Quan pot: Laia Prova" in staff.get(person_url(laia)).content.decode()
    assert answer(laia, 9, 10) == availability.CANNOT
    assert AuditEntry.objects.filter(action=availability.CHANGED).count() == 1
    outsider = make_admin(R.SECRETARY).person  # no fa classe
    assert staff.get(person_url(outsider)).status_code == 404
    RolePermission.objects.filter(permission_code="activities.manage").update(scope="read")
    assert staff.get(person_url(laia)).status_code == 404


def test_a_change_after_being_assigned_warns_and_removes_nobody(enter, manager, pool):
    """Criteri 5."""
    laia = teacher("Laia")
    session = lesson(course(manager, "Curs A"), pool, (10, 11), laia)
    client = enter(laia)
    Notice.objects.all().delete()
    client.post(person_url(laia), sent("si"))  # ara hi quadra: cap avís
    assert not Notice.objects.exists()
    client.post(person_url(laia), sent("no", starts_at="09:00", ends_at="12:00"))
    notice = Notice.objects.get(account=manager)
    assert notice.url == person_url(laia) and "14/06/2027 a les 10:00" in notice.text
    assert "Laia" not in notice.title + notice.text
    assert list(session.instructors.all()) == [laia]
    page = main_of(client.get(person_url(laia)).content.decode())
    assert "Curs A: piscina" in page and "No pot" in page
    client.post(person_url(laia), sent("no"))  # ja se'n sabia
    assert Notice.objects.filter(account=manager).count() == 1


def test_her_page_does_not_show_a_draft(enter, staff, manager, pool):
    laia = teacher("Laia")
    lesson(a_course(manager, title="Curs en esborrany"), pool, (10, 11), laia)
    assert "Curs en esborrany" not in enter(laia).get(person_url(laia)).content.decode()
    assert "Curs en esborrany" in enter(manager.person).get(person_url(laia)).content.decode()
