"""Comptador «socis impagats» per a la cua de feina de l'Inici d'administració
(`roster.unpaid_count`). Compta el mateix que el llistat de socis filtrat per «Impagat» (P4; una
persona anonimitzada no hi surt); sense P4, 0. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import Person
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import roster
from apps.members.models import Member
from apps.members.tests.test_roster import NO_ACCESS, admin_client, make_member

pytestmark = pytest.mark.django_db
UNPAID = Member.Status.UNPAID


@pytest.fixture
def members():
    make_member(1, "Anna", status=UNPAID)
    make_member(2, "Pere", status=UNPAID)
    make_member(3, "Joana", status=Member.Status.ACTIVE)
    gone = make_member(4, "Oriol", status=UNPAID)
    Person.objects.filter(pk=gone.person_id).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-9001"
    )


@pytest.mark.parametrize("role", ["secretary", "administrator", "treasurer"])
def test_counts_the_unpaid_members_of_the_list(make_admin, members, role):  # noqa: F811
    assert roster.unpaid_count(make_admin(role)) == 2


def test_zero_when_nobody_is_unpaid(make_admin):  # noqa: F811
    make_member(1, status=Member.Status.ACTIVE)
    assert roster.unpaid_count(make_admin("secretary")) == 0


@pytest.mark.parametrize("role", NO_ACCESS)
def test_without_p4_it_is_zero(make_admin, members, role):  # noqa: F811
    assert roster.unpaid_count(make_admin(role)) == 0


@pytest.mark.parametrize("role", ["secretary", "treasurer"])
def test_it_matches_the_rows_of_the_filtered_list(make_admin, members, role):  # noqa: F811
    account = make_admin(role)
    url = reverse("administration:members_list") + f"?estat={UNPAID}"
    page = admin_client(account).get(url).context["listing"].page
    assert page.paginator.count == roster.unpaid_count(account) == 2
