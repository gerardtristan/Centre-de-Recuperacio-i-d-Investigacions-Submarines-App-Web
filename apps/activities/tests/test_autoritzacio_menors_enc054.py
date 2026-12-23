"""ENC-054 (P-1053 B, decisió 130; RN-M02-69; protocol de menors, §6): els menors que la decisió 128
no cobreix s'inscriuen com sempre i porten «Falta l'autorització» fins que el taulell o el
responsable de l'activitat registra que el club la té. Sense ella no es poden marcar com a
assistents. Només dades inventades."""

import datetime
import html

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import attendance, guardians, guests
from apps.activities.models import Activity, Attendance, Enrolment, EnrolmentGuardian
from apps.core import privacy
from apps.core.models import AuditEntry, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.models import Member

from .helpers import an_outing
from .test_attendance import DAY, a_session, course, enrolled, manager, opened  # noqa: F401 (fixtures)
from .test_convidats_menors_enc025 import GUARDIAN

pytestmark = pytest.mark.django_db
S, R = Enrolment.Status, Role.Code
BADGE = "Falta l'autorització"
SIXTEEN = datetime.date(DAY.year - 16, 1, 1)
TWELVE = datetime.date(DAY.year - 12, 1, 1)


def born(row, date, member=False):
    Person.objects.filter(pk=row.person_id).update(birth_date=date)
    if member:
        from .helpers import a_member

        young = a_member(account=False)
        Member.objects.filter(person=young).update(person=row.person_id)
    return Enrolment.objects.get(pk=row.pk)


@pytest.fixture
def outing(manager):  # noqa: F811
    return opened(an_outing(manager))


@pytest.fixture
def young(outing):
    return born(enrolled(outing, "Jove"), SIXTEEN)


def participants(activity):
    return reverse("administration:activity_participants", args=[activity.pk])


def manage(row):
    return reverse("administration:activity_participant_manage", args=[row.activity_id, row.pk])


def text(response):
    return html.unescape(response.content.decode())


# --- Qui la necessita ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("birth", "expected"),
    [
        (datetime.date(DAY.year - 18, DAY.month, DAY.day), False),  # fa 18 anys el mateix dia
        (datetime.date(DAY.year - 18, DAY.month, DAY.day + 1), True),  # els fa l'endemà
        (SIXTEEN, True),
        (None, False),  # sense data no se sap: com fins ara
    ],
)
def test_the_age_is_the_one_of_the_day_of_the_activity(outing, birth, expected):
    row = born(enrolled(outing), birth)
    assert outing.starts_on == DAY and guardians.unauthorised(row) is expected


def test_a_child_member_needs_it_and_a_child_guest_with_a_representative_has_it(manager, outing):  # noqa: F811
    member = born(enrolled(outing, "Socia"), TWELVE, member=True)
    assert guardians.unauthorised(member) and not guardians.needed(member.person)
    guest = born(enrolled(outing, "Convidat"), TWELVE)
    assert guardians.unauthorised(guest)
    with pytest.raises(ValidationError):  # li calen les dades del representant (decisió 128)
        guardians.authorise(guest, by=manager)
    guests.record_guardian(guest, GUARDIAN, by=manager)
    assert not guardians.unauthorised(Enrolment.objects.get(pk=guest.pk))


def test_a_former_member_under_14_still_needs_the_representative(manager, outing):  # noqa: F811
    row = born(enrolled(outing), TWELVE, member=True)
    guardians.authorise(row, by=manager)
    assert not guardians.missing(row)
    Member.objects.filter(person=row.person_id).delete()
    assert guardians.missing(row)  # l'autorització sola no diu a qui s'ha d'escriure


# --- Qui la registra -----------------------------------------------------------------------------


def test_the_desk_records_who_and_when_and_nothing_else(manager, young):  # noqa: F811
    guardians.authorise(young, by=manager)
    row = EnrolmentGuardian.objects.get(enrolment=young)
    assert (row.name, row.email, row.phone, row.recorded_by) == ("", "", "", manager)
    entry = AuditEntry.objects.get(action=guardians.AUTHORISED)
    assert (entry.actor_account, entry.target_id) == (manager, str(young.pk))
    with pytest.raises(ValidationError):  # una vegada
        guardians.authorise(young, by=manager)


def test_the_responsible_of_the_activity_can_and_other_roles_cannot(outing, young, make_admin):  # noqa: F811
    keeper = make_admin(R.EQUIPMENT_MANAGER)  # veu els participants (AC8) i no té AC5
    others = [keeper, make_admin(R.SECRETARY), make_admin(R.INSTRUCTOR), make_admin(R.BOARD)]
    for account in others:
        with pytest.raises(Http404):
            guardians.authorise(young, by=account)
    Activity.objects.filter(pk=outing.pk).update(responsible=keeper.person)
    guardians.authorise(Enrolment.objects.get(pk=young.pk), by=keeper)
    assert EnrolmentGuardian.objects.get().recorded_by == keeper


def test_being_responsible_without_seeing_the_participants_is_not_enough(outing, young, make_admin):  # noqa: F811
    secretary = make_admin(R.SECRETARY)
    Activity.objects.filter(pk=outing.pk).update(responsible=secretary.person)
    with pytest.raises(Http404):
        guardians.authorise(Enrolment.objects.get(pk=young.pk), by=secretary)


# --- «Participants» i «Gestiona» -----------------------------------------------------------------


def test_the_badge_until_it_is_recorded_and_never_the_age(login_as, make_admin, manager, young):  # noqa: F811
    keeper = login_as(make_admin(R.EQUIPMENT_MANAGER), AREA_ADMIN)
    page = text(keeper.get(participants(young.activity)))
    assert BADGE in page and str(SIXTEEN.year) not in page and manage(young) not in page
    assert keeper.get(manage(young)).status_code == 404
    client = login_as(manager, AREA_ADMIN)
    assert manage(young) in text(client.get(participants(young.activity)))
    assert "Registra l'autorització" in text(client.get(manage(young)))
    refused = client.post(manage(young), {"accio": "autoritza"})  # sense marcar la casella
    assert refused.status_code == 200 and "Marca que el club" in text(refused)
    assert not EnrolmentGuardian.objects.exists()
    sent = client.post(manage(young), {"accio": "autoritza", "authorised": "on"})
    assert sent.status_code == 303
    assert BADGE not in text(client.get(participants(young.activity)))


# --- «Passar llista» -----------------------------------------------------------------------------


def test_without_it_present_is_refused_and_absent_is_not(manager, young):  # noqa: F811
    with pytest.raises(ValidationError, match="Falta l'autorització"):
        attendance.mark(young, present=True, by=manager, today=DAY)
    assert attendance.mark(young, present=False, by=manager, today=DAY).present is False
    with pytest.raises(ValidationError, match="Falta l'autorització"):
        attendance.mark(young, present=True, by=manager, today=DAY)
    guardians.authorise(young, by=manager)
    assert attendance.mark(young, present=True, by=manager, today=DAY).present is True


def test_the_instructor_sees_it_and_the_server_says_why(login_as, course):  # noqa: F811
    row = born(course.student, SIXTEEN)
    roll = attendance.roll(course.activity, course.first, viewer=course.own, today=DAY)
    assert roll.unauthorised and roll.rows[0].unauthorised
    Activity.objects.filter(pk=course.activity.pk).update(starts_on=datetime.date(2026, 6, 14))
    session = a_session(
        course.manager, course.activity, datetime.date(2026, 6, 14), course.own.person
    )
    url = reverse("administration:attendance_roll_session", args=[course.activity.pk, session.pk])
    client = login_as(course.own, AREA_ADMIN)
    page = text(client.get(url))
    assert BADGE in page and participants(course.activity) not in page
    assert 'value="0"' in page and 'name="present" value="1"' not in page
    sent = {"inscripcio": row.pk, "present": "1"}
    refused = client.post(url, sent, headers={"accept": "application/json"})
    assert refused.status_code == 400 and BADGE in refused.json()["error"]
    assert not Attendance.objects.exists()


def test_who_has_not_paid_carries_it_too_and_the_page_says_what_to_do(login_as, manager, outing):  # noqa: F811
    row = born(enrolled(outing, "Pendent", S.PENDING_PAYMENT), SIXTEEN)
    client, url = (
        login_as(manager, AREA_ADMIN),
        reverse("administration:attendance_roll", args=[outing.pk]),
    )
    page = text(client.get(url))
    assert "Pendents de pagament" in page and page.count(f"</span> {BADGE}</span>") == 1
    assert participants(outing) in page  # on es registra
    guardians.authorise(row, by=manager)
    assert BADGE not in text(client.get(url))


# --- RGPD ----------------------------------------------------------------------------------------


def test_the_export_says_when_and_the_erasure_keeps_only_that(manager, young, make_admin):  # noqa: F811
    guardians.authorise(young, by=manager)
    exported = privacy.export_person(young.person)["activitats"]["inscripcions"][0]
    assert exported["autoritzacio_del_representant_registrada_el"]
    Enrolment.objects.filter(pk=young.pk).update(status=S.CANCELLED, cancelled_reason="Inventat")
    privacy.anonymise_person(young.person, by=make_admin(R.ADMINISTRATOR))
    row = EnrolmentGuardian.objects.get()
    assert row.authorised_at and (row.name, row.email, row.phone) == ("", "", "")
