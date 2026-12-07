"""`services.active_member_person_ids` (T-M07-42): només els socis actius d'una persona activa, en
una sola consulta. Només dades inventades."""

import datetime

import pytest

from apps.core.models import Person
from apps.members import services
from apps.members.models import Member, MembershipType

pytestmark = pytest.mark.django_db
S = Member.Status


def _member(status, number, person_status=Person.Status.ACTIVE):
    person = Person.objects.create(first_name="Sòcia", last_name=f"Inventada {number}",
                                   origin="web")  # fmt: skip
    Member.objects.create(
        person=person, member_number=number, type=MembershipType.objects.get(code="full"),
        status=status, joined_on=datetime.date(2026, 1, 1),
    )  # fmt: skip
    if person_status != Person.Status.ACTIVE:
        Person.objects.filter(pk=person.pk).update(status=person_status, anonymous_ref="A-9998")
    return person


def test_only_active_members_of_active_people(django_assert_num_queries):
    active = _member(S.ACTIVE, 1)
    for number, status in enumerate((S.PENDING, S.UNPAID, S.LEFT), start=2):
        _member(status, number)
    _member(S.ACTIVE, 9, person_status=Person.Status.ANONYMISED)
    with django_assert_num_queries(1):
        assert services.active_member_person_ids() == {active.pk}
