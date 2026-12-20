# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""Comptador «homologacions pendents» per a la cua de feina de l'Inici d'administració
(`filings.pending_homologations_count`). Compta el mateix que la llista «Homologacions pendents»
(AC26, sense abast per objecte: totes les obertes); sense AC26, 0. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import filings
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_member
from .test_filings import levels, padi_cert, secretary  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code


def open_ones(levels, secretary):
    requested = filings.request_homologation(padi_cert(a_member().person, levels[0]), by=secretary)
    filed = filings.request_homologation(padi_cert(a_member().person, levels[0]), by=secretary)
    filings.mark_filed(filed, by=secretary)
    rejected = filings.request_homologation(padi_cert(a_member().person, levels[0]), by=secretary)
    filings.reject(rejected, by=secretary, reason="Motiu inventat.")
    return requested, filed


def test_counts_requested_and_filed_but_not_closed(levels, secretary):
    open_ones(levels, secretary)
    assert filings.pending_homologations_count(secretary) == 2


def test_zero_when_nothing_is_pending(levels, secretary):
    assert filings.pending_homologations_count(secretary) == 0


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.COURSES_MANAGER, R.TREASURER, R.BOARD])
def test_without_ac26_it_is_zero(levels, secretary, make_admin, role):
    open_ones(levels, secretary)
    assert filings.pending_homologations_count(make_admin(role)) == 0


def test_a_personal_account_gets_zero(levels, secretary):
    open_ones(levels, secretary)
    assert filings.pending_homologations_count(a_member("Pau")) == 0


def test_it_matches_the_rows_of_the_list(levels, secretary, login_as):
    open_ones(levels, secretary)
    response = login_as(secretary, AREA_ADMIN).get(reverse("administration:filings"))
    assert len(response.context["rows"]) == filings.pending_homologations_count(secretary) == 2
