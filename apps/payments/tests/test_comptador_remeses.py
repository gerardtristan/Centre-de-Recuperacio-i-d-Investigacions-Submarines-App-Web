"""Comptador «remeses per enviar» per a la cua de feina de l'Inici d'administració
(`remittances.to_send_count`): les remeses de la pantalla de remeses que encara no s'han enviat al
banc (esborrany o avisada). B3, sense abast per objecte; sense B3, 0. Només dades inventades."""

from datetime import date

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments import remittances
from apps.payments.models import DirectDebitRemittance
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
S = DirectDebitRemittance.Status


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return make_admin(R.TREASURER)


def remittance(status, by):
    return DirectDebitRemittance.objects.create(
        period="2026-12", collection_date=date(2026, 12, 20), status=status, item_count=1,
        total_cents=3500, created_by=by,
    )  # fmt: skip


@pytest.fixture
def all_states(treasurer):
    for status in S.values:
        remittance(status, treasurer)


def test_counts_draft_and_notified_only(treasurer, all_states):
    assert remittances.to_send_count(treasurer) == 2


def test_zero_when_everything_is_sent(treasurer):
    remittance(S.SENT_TO_BANK, treasurer)
    remittance(S.SETTLED, treasurer)
    assert remittances.to_send_count(treasurer) == 0


@pytest.mark.parametrize("role", [R.SECRETARY, R.ADMINISTRATOR, R.PRESIDENT, R.BOARD])
def test_without_b3_it_is_zero(make_admin, all_states, role):  # noqa: F811
    assert remittances.to_send_count(make_admin(role)) == 0


def test_it_matches_the_list(treasurer, all_states):
    listed = client_for(treasurer).get(reverse("administration:payments_remittances"))
    to_send = [row for row in listed.context["listing"].page if row.status in remittances.TO_SEND]
    assert len(to_send) == remittances.to_send_count(treasurer) == 2
