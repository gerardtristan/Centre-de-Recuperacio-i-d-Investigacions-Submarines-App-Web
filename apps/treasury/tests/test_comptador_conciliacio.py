# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""Comptador «línies del banc sense conciliar» per a la cua de feina de l'Inici d'administració
(`reconciliation.unreconciled_count`): les línies pendents o proposades que compta la pantalla de
conciliació (T1, sense abast per objecte); sense T1, 0. Només llegeix: no fa el `refresh` de la
pantalla. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.treasury import reconciliation
from apps.treasury.references import transfer_reference
from apps.treasury.tests.test_reconciliation import lines
from apps.treasury.tests.test_reconciliation_views import quota, treasurer  # noqa: F401
from apps.treasury.tests.test_views import MANAGEMENT_ROLES, WITH_T1, client_for

pytestmark = pytest.mark.django_db
PAGE = reverse("administration:treasury_reconciliation")


@pytest.fixture
def statement(treasurer, quota):
    return lines(
        treasurer,
        (9000, f"TRANSF {transfer_reference(quota)} M INVENTADA"),
        (1234, "INGRES INVENTAT A"),
        (5678, "INGRES INVENTAT B"),
    )


def test_new_lines_count_before_the_screen_is_opened(treasurer, statement):
    assert reconciliation.unreconciled_count(treasurer) == 3


def test_reconciled_and_excluded_lines_do_not_count(treasurer, statement):
    reconciliation.refresh()
    proposed, other, _pending = statement
    reconciliation.confirm(proposed, by=treasurer)
    reconciliation.exclude(other, reason="Ingrés d'una altra entitat (prova)", by=treasurer)
    assert reconciliation.unreconciled_count(treasurer) == 1


def test_zero_without_any_statement(treasurer):
    assert reconciliation.unreconciled_count(treasurer) == 0


@pytest.mark.parametrize("role", [role for role in MANAGEMENT_ROLES if role not in WITH_T1])
def test_without_t1_it_is_zero(make_admin, statement, role):
    assert reconciliation.unreconciled_count(make_admin(role)) == 0


@pytest.mark.parametrize("role", sorted(WITH_T1))
def test_it_matches_the_count_of_the_screen(make_admin, treasurer, statement, role):
    account = make_admin(role)
    before = reconciliation.unreconciled_count(account)
    shown = client_for(account).get(PAGE).context["open"]
    assert before == shown == reconciliation.unreconciled_count(account) == 3
