"""Comptador «candidats a impagat» per a la cua de feina del tresorer (ENC-015;
`fees.unpaid_candidates_count`). Compta el mateix que «Quotes i impagats» marca com a «Candidat a
impagat» (P10); sense P10, 0. Només dades inventades."""

from datetime import timedelta

import pytest
from django.urls import reverse

from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import fees
from apps.members.fee_rules import local_today
from apps.members.tests.test_cards import make_member
from apps.members.tests.test_instalments_049 import annual
from apps.members.tests.test_roster import NO_ACCESS, admin_client
from apps.members.tests.test_unpaid_candidates_18d import BADGE

pytestmark = pytest.mark.django_db


@pytest.fixture
def members():
    today = local_today()
    annual(make_member("Anna", 1301, document="00000001R"), today - timedelta(days=31))
    annual(make_member("Berta", 1302, document="00000002W"), today - timedelta(days=40))
    annual(make_member("Carla", 1303, document="00000003A"), today)  # encara no fa 30 dies


@pytest.mark.parametrize("role", ["treasurer", "secretary", "administrator"])
def test_it_matches_the_candidates_of_the_fees_screen(make_admin, members, role):  # noqa: F811
    account = make_admin(role)
    client = admin_client(account)
    url = reverse("administration:fees")
    filtered = client.get(url, {"quota": fees.CANDIDATE}).context["page"]
    assert client.get(url).text.count(BADGE) == filtered.paginator.count == 2
    assert fees.unpaid_candidates_count(account) == 2


def test_zero_when_nobody_is_a_candidate(make_admin):  # noqa: F811
    annual(make_member(), local_today())
    assert fees.unpaid_candidates_count(make_admin("treasurer")) == 0


@pytest.mark.parametrize("role", NO_ACCESS)
def test_without_p10_it_is_zero(make_admin, members, role):  # noqa: F811
    assert fees.unpaid_candidates_count(make_admin(role)) == 0
