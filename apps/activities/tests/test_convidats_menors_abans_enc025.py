"""ENC-025, segona part (P-1052 B, decisió 128; RN-M02-35): una inscripció d'un convidat menor de 14
anys d'abans de l'ENC-025, sense representant. No rep cap correu ni cap plaça fins que el taulell el
registra a «Gestiona», que també en corregeix les dades. Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import deadlines, enrolment, guardians, guests, waitlist
from apps.activities.models import Activity, Enrolment, EnrolmentGuardian
from apps.core import audit, mail
from apps.core.models import AuditEntry, GuestLink, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_member, a_personal_account, an_open_outing
from .test_convidats_menors_enc025 import (
    CHILD,
    GUARDIAN,
    OWN,
    TO,
    S,
    addresses,
    data,
    text,
    texts,  # noqa: F401 (fixture)
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def outing(manager):
    return an_open_outing(manager, open_to_non_members=True)


def an_earlier_child(outing, email=OWN):
    """Un convidat menor de 14 anys inscrit abans de l'ENC-025, sense representant."""
    person = Person.objects.create(
        first_name="Pol", last_name="Petit Inventat", origin="guest", contact_email=email,
        birth_date=datetime.date(2000, 1, 1),
    )  # fmt: skip
    row = enrolment.enrol(
        outing, person, channel=Enrolment.Channel.GUEST, actor=audit.ANONYMOUS
    )  # adult, per crear-la amb el servei
    Person.objects.filter(pk=person.pk).update(birth_date=CHILD)
    return Enrolment.objects.select_related("person", "activity").get(pk=row.pk)


def manage(row):
    return reverse("administration:activity_participant_manage", args=[row.activity_id, row.pk])


def test_an_earlier_child_gets_no_email_until_the_desk_records_it(login_as, manager, outing):
    row = an_earlier_child(outing)
    assert mail.recipient_for(row.person) == ""
    page = reverse("administration:activity_participants", args=[outing.pk])
    client = login_as(manager, AREA_ADMIN)
    assert "Falta el representant" in text(client.get(page))
    assert "Encara no té representant registrat" in text(client.get(manage(row)))
    sent = {"accio": "representant", **{f"rep-{k}": v for k, v in GUARDIAN.items()}}
    bad = client.post(manage(row), {**sent, "rep-guardian_phone": ""})
    assert bad.status_code == 200 and not EnrolmentGuardian.objects.exists()
    assert client.post(manage(row), sent).status_code == 303
    assert mail.recipient_for(row.person) == TO
    assert addresses(template="enllac-convidat") == {TO}  # l'enllaç per pagar, ara
    assert GuestLink.objects.filter(charge=row.charge, replaced_by=None).count() == 1
    assert "Falta el representant" not in text(client.get(page))


def test_the_representative_is_corrected_with_the_old_value_in_the_audit_log(manager, outing):
    row = guests.enrol_guest(outing, data(**GUARDIAN), by=manager)
    new = {**GUARDIAN, "guardian_email": "nou@example.org"}
    guests.record_guardian(row, new, by=manager)
    entry = AuditEntry.objects.get(action=guardians.CHANGED)
    assert (entry.field, entry.old_value, entry.new_value) == ("email", TO, "nou@example.org")
    assert mail.recipient_for(row.person) == "nou@example.org"
    assert GuestLink.objects.filter(charge=row.charge, replaced_by=None).count() == 1


def test_only_ac5_records_it_and_only_when_it_is_needed(manager, outing, make_admin):  # noqa: F811
    row = an_earlier_child(outing)
    with pytest.raises(Http404):
        guests.record_guardian(row, GUARDIAN, by=make_admin(Role.Code.SECRETARY))
    Person.objects.filter(pk=row.person_id).update(birth_date=datetime.date(1990, 1, 1))
    with pytest.raises(ValidationError):
        guests.record_guardian(row, GUARDIAN, by=manager)


def test_the_waiting_list_skips_the_child_without_a_representative(manager):
    outing = an_open_outing(manager, open_to_non_members=True, max_places=1)
    enrolment.enrol(outing, (a := a_member()).person, channel="account", actor=a)
    child = an_earlier_child(outing)
    after = a_member()
    second = enrolment.enrol(outing, after.person, channel="account", actor=after)
    assert child.status == S.WAITLISTED
    Activity.objects.filter(pk=outing.pk).update(max_places=2)
    deadlines.run_deadlines()
    child.refresh_from_db()
    second.refresh_from_db()
    assert (child.status, child.waitlist_position, second.status) == (S.WAITLISTED, 1, S.OFFERED)
    Activity.objects.filter(pk=outing.pk).update(max_places=3)
    with pytest.raises(ValidationError, match="tutor legal"):
        waitlist.offer_to(child, by=manager)

    guests.record_guardian(child, GUARDIAN, by=manager)
    deadlines.run_deadlines()
    child.refresh_from_db()
    assert child.status == S.OFFERED and addresses(person=child.person) == {TO}
    assert deadlines.accept_offer(child, actor=manager).status == S.PENDING_PAYMENT


def test_an_offer_made_before_cannot_be_accepted_without_it(manager):
    outing = an_open_outing(manager, open_to_non_members=True, max_places=1)
    enrolment.enrol(outing, (a := a_member()).person, channel="account", actor=a)
    child = an_earlier_child(outing)
    Activity.objects.filter(pk=outing.pk).update(max_places=2)
    adult = datetime.date(1990, 1, 1)
    Person.objects.filter(pk=child.person_id).update(birth_date=adult)
    deadlines.run_deadlines()
    Person.objects.filter(pk=child.person_id).update(birth_date=CHILD)
    child = Enrolment.objects.get(pk=child.pk)
    with pytest.raises(ValidationError, match="tutor legal"):
        deadlines.accept_offer(child, actor=manager)
    own = a_personal_account(child.person)
    with pytest.raises(ValidationError, match="contacte amb el club"):
        deadlines.accept_offer(child, actor=own)
