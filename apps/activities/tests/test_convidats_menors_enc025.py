"""ENC-025 (P-1052 B, decisió 128; RN-M02-35 i RN-M01-78; protocol de menors §6 i §8): qui té menys
de 14 anys i no és soci no s'inscriu al web; ho fa el taulell amb les dades i l'autorització del
representant, que rep tots els correus. Només dades inventades."""

import datetime
import html

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import enrolment, guardians, guests, notifications
from apps.activities import privacy as activities_privacy
from apps.activities.models import Enrolment, EnrolmentGuardian
from apps.core import guest_links, mail, privacy
from apps.core.models import (
    AuditEntry,
    Consent,
    GuestLink,
    LegalText,
    OutgoingEmail,
    Person,
    Role,
)
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.models import Member
from apps.website import clients

from .helpers import a_member, a_personal_account, an_open_outing

pytestmark = pytest.mark.django_db

S = Enrolment.Status
CHILD = datetime.date(2016, 5, 1)
GUARDIAN = {
    "guardian_name": "Montse Representant Inventada",
    "guardian_email": "montse@example.org",
    "guardian_phone": "600000001",
    "guardian_authorised": True,
}
TO = GUARDIAN["guardian_email"]
OWN = "propi@example.org"


@pytest.fixture(autouse=True)
def texts():
    LegalText.objects.get_or_create(
        kind="privacy", version=1, defaults={"content": "Política inventada."}
    )


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def outing(manager):
    return an_open_outing(manager, open_to_non_members=True)


def data(**fields):
    return {
        "first_name": "Nil", "last_name": "Petit Inventat", "contact_email": OWN,
        "phone": "600000009", "birth_date": CHILD, "accept_privacy": True, **fields,
    }  # fmt: skip


def detail(activity):
    return reverse("administration:activity_detail", args=[activity.pk])


def text(response):
    return html.unescape(response.content.decode())


def addresses(**filters):
    return set(OutgoingEmail.objects.filter(**filters).values_list("to_address", flat=True))


# --- El web --------------------------------------------------------------------------------------


def test_the_public_channel_creates_nothing_and_only_says_to_contact_the_club(outing):
    with pytest.raises(enrolment.GuardianNeeded) as error:
        guests.enrol_guest(outing, data(**GUARDIAN))
    message = error.value.messages[0]
    assert "contacte amb el club" in message and "14" not in message and "edat" not in message
    assert not Enrolment.objects.exists() and not Person.objects.filter(origin="guest").exists()


def test_a_child_with_an_account_cannot_enrol_and_the_typed_date_is_not_kept(login_as, outing):
    account = a_personal_account()
    client = login_as(account, AREA_PERSONAL)
    url = reverse("activities:member_enrol", args=[outing.pk])
    shown = text(client.post(url, {"birth_date": "2016-05-01"}))
    assert str(guardians.CONTACT_CLUB) in shown and "representant" not in shown
    account.person.refresh_from_db()
    assert account.person.birth_date is None and not Enrolment.objects.exists()

    Person.objects.filter(pk=account.person_id).update(birth_date=CHILD)
    shown = text(client.get(url))
    assert str(guardians.CONTACT_CLUB) in shown and "Inscriu-me" not in shown
    client.post(url)
    assert not Enrolment.objects.exists()


def test_from_14_years_on_and_for_young_members_nothing_changes(login_as, manager, outing):
    today = datetime.date.today()
    fourteen = data(birth_date=today.replace(year=today.year - 14, day=1))
    row = guests.enrol_guest(outing, fourteen)
    assert row.person.contact_email == OWN and addresses(template="enllac-convidat") == {OWN}
    young = a_member()
    Person.objects.filter(pk=young.person_id).update(birth_date=CHILD)
    young.person.refresh_from_db()
    url = reverse("activities:member_enrol", args=[outing.pk])
    login_as(young, AREA_PERSONAL).post(url)
    assert Enrolment.objects.filter(person=young.person).exists()
    assert not EnrolmentGuardian.objects.exists()


# --- El taulell ----------------------------------------------------------------------------------


@pytest.mark.parametrize("name", list(GUARDIAN))
def test_the_desk_cannot_enrol_without_every_piece_of_the_representative(manager, outing, name):
    given = {**data(), **GUARDIAN, name: False if name == "guardian_authorised" else " "}
    with pytest.raises(ValidationError):
        guests.enrol_guest(outing, given, by=manager)
    assert not Enrolment.objects.exists() and not Person.objects.filter(origin="guest").exists()


def test_the_desk_enrols_and_every_email_goes_to_the_representative(manager, outing):
    row = guests.enrol_guest(outing, data(**GUARDIAN), by=manager)
    assert (row.person.contact_email, row.person.phone) == ("", "")  # mínim de dades del menor
    guardian = row.guardian
    assert (guardian.email, guardian.recorded_by) == (TO, manager) and guardian.authorised_at
    consent = Consent.objects.get(person=row.person, legal_text__kind="privacy")
    assert consent.given_by == Consent.GivenBy.GUARDIAN
    assert mail.recipient_for(row.person) == TO
    notifications.notify_cancelled(row, by_club=True)
    sent = set(OutgoingEmail.objects.values_list("template", flat=True))
    assert {"enllac-convidat", notifications.CANCELLED} <= sent
    assert addresses() == {TO}
    entry = AuditEntry.objects.get(action=guardians.RECORDED)
    assert entry.actor_account == manager and entry.details == {"enrolment": row.pk}


def test_the_screen_asks_for_the_representative_only_when_needed(login_as, manager, outing):
    client = login_as(manager, AREA_ADMIN)
    assert "Nom i cognoms del representant" not in text(client.get(detail(outing)))
    sent = {"inscripcio_presencial": "1", "presencial-first_name": "Nil",
            "presencial-last_name": "Petit Inventat", "presencial-birth_date": "2016-05-01",
            "presencial-accept_privacy": "on"}  # fmt: skip
    asked = text(client.post(detail(outing), sent))
    assert "Nom i cognoms del representant" in asked and not Enrolment.objects.exists()
    sent |= {f"presencial-{k}": "on" if v is True else v for k, v in GUARDIAN.items()}
    assert client.post(detail(outing), sent).status_code == 303
    assert Enrolment.objects.get().guardian.phone == GUARDIAN["guardian_phone"]


def test_the_no_to_information_is_kept_with_the_address_of_the_representative(
    login_as, manager, outing
):
    """Com a «Fer-se soci» (T-M07-36d): el taulell no demana cap correu del menor."""
    client = login_as(manager, AREA_ADMIN)
    sent = {"inscripcio_presencial": "1", "presencial-first_name": "Nil",
            "presencial-last_name": "Petit Inventat", "presencial-birth_date": "2016-05-01",
            "presencial-accept_privacy": "on", f"presencial-{clients.FIELD}": "on"}  # fmt: skip
    sent |= {f"presencial-{k}": "on" if v is True else v for k, v in GUARDIAN.items()}
    assert client.post(detail(outing), sent).status_code == 303
    assert clients.objected(TO)


def test_a_known_child_chosen_in_the_search_needs_it_too(login_as, manager, outing):
    child = Person.objects.create(first_name="Pol", last_name="Petit Inventat", origin="guest",
                                  birth_date=CHILD)  # fmt: skip
    client = login_as(manager, AREA_ADMIN)
    sent = {"inscripcio_persona": "1", "persona": child.pk}
    asked = text(client.post(detail(outing), sent))
    assert "persona-guardian_name" in asked and f'value="{child.pk}"' in asked
    assert not Enrolment.objects.exists()
    sent |= {f"persona-{k}": "on" if v is True else v for k, v in GUARDIAN.items()}
    assert client.post(detail(outing), sent).status_code == 303
    assert Enrolment.objects.get().guardian.email == TO
    assert addresses(template="enllac-convidat") == {TO}


def test_for_an_adult_the_representative_is_not_kept(manager, outing):
    adult = data(birth_date=datetime.date(1990, 5, 1), **GUARDIAN)
    row = guests.enrol_guest(outing, adult, by=manager)
    assert not EnrolmentGuardian.objects.exists() and row.person.contact_email == OWN


# --- El destinatari i l'enllaç nou ---------------------------------------------------------------


def test_the_representative_asks_for_a_new_link_with_their_address(manager, outing, rf):
    row = guests.enrol_guest(outing, data(**GUARDIAN), by=manager)
    guest_links.request_new(rf.post("/"), TO)
    assert GuestLink.objects.filter(charge=row.charge).count() == 2
    assert addresses(template="enllac-convidat") == {TO}


def test_a_child_without_anyone_to_write_to_asks_and_nothing_breaks(manager, outing, rf):
    row = guests.enrol_guest(outing, data(**GUARDIAN), by=manager)
    EnrolmentGuardian.objects.all().delete()
    Person.objects.filter(pk=row.person_id).update(contact_email=OWN)
    guest_links.request_new(rf.post("/"), OWN)
    assert GuestLink.objects.filter(charge=row.charge).count() == 1


def test_the_most_recent_representative_wins_and_a_later_membership_too(manager, outing):
    row = guests.enrol_guest(outing, data(**GUARDIAN), by=manager)
    other = an_open_outing(manager, open_to_non_members=True)
    new = {**GUARDIAN, "guardian_email": "segon@example.org"}
    guests.enrol_existing(other, row.person_id, by=manager, guardian=new)
    assert mail.recipient_for(row.person) == "segon@example.org"


# --- RGPD ----------------------------------------------------------------------------------------


def test_the_export_says_when_and_the_erasure_removes_the_representative(
    manager, outing, make_admin  # noqa: F811
):  # fmt: skip
    row = guests.enrol_guest(outing, data(**GUARDIAN), by=manager)
    guardians.save(row, {**GUARDIAN, "guardian_name": "Nom Corregit"}, by=manager)
    exported = privacy.export_person(row.person)["activitats"]
    assert exported["inscripcions"][0]["autoritzacio_del_representant_registrada_el"]
    assert TO not in repr(exported) and "Nom Corregit" not in repr(exported)
    assert any("representant" in line for line in activities_privacy.describe(row.person))

    Enrolment.objects.filter(pk=row.pk).update(status=S.CANCELLED, cancelled_reason="Inventat")
    privacy.anonymise_person(row.person, by=make_admin(Role.Code.ADMINISTRATOR))

    guardian = EnrolmentGuardian.objects.get()
    assert (guardian.name, guardian.email, guardian.phone) == ("", "", "")
    assert guardian.authorised_at and guardian.recorded_by == manager
    log = repr([vars(e) for e in AuditEntry.objects.all()])
    assert TO not in log and "Nom Corregit" not in log and "Montse" not in log
    assert not OutgoingEmail.objects.filter(to_address=TO).exclude(status="queued").exists()


def test_a_child_member_keeps_the_representative_of_the_membership(outing):
    young = a_member(account=False)
    Person.objects.filter(pk=young.pk).update(birth_date=CHILD)
    young.refresh_from_db()
    assert Member.objects.filter(person=young).exists() and not guardians.needed(young)
