"""ENC-009 (b), D-21: «Altres ingressos», la llista i el formulari per registrar un patrocini, un
donatiu o un altre ingrés amb el seu moviment a la tresoreria (MG4; P-M09-C). Un ajut no s'hi
registra: va per la seva sol·licitud (D-34). Sense MG4, «no trobat». Només dades inventades."""

from datetime import date

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Department, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses import income
from apps.expenses.models import OtherIncome
from apps.margins.models import Period
from apps.treasury.models import Movement, TreasuryAccount

pytestmark = pytest.mark.django_db
R = Role.Code
URL = "/gestio/despeses/ingressos/"


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    def login(role):
        return login_as(make_admin(role), AREA_ADMIN)

    return login


def form(**extra):
    return {
        "kind": "sponsorship",
        "payer": "Nàutica Inventada SL",
        "amount": "1200,50",
        "account": TreasuryAccount.objects.get(name="Banc principal").pk,
        "value_date": "2026-10-20",
        "department": Department.objects.get(name="General").pk,
        **extra,
    }


def test_the_route_is_the_planned_one():
    assert reverse("administration:other_income") == URL


def test_the_treasurer_records_a_sponsorship_with_its_movement(as_role):
    client = as_role(R.TREASURER)
    html = main_of(client.get(URL).content.decode())
    assert "Registra un ingrés" in html and "Cap ingrés." in html

    response = client.post(URL, form())
    assert response.status_code == 303
    record = OtherIncome.objects.get()
    assert (record.kind, record.amount_cents, record.payer) == (
        "sponsorship",
        120050,
        "Nàutica Inventada SL",
    )
    movement = Movement.objects.get(kind=Movement.Kind.OTHER_INCOME)
    assert record.movement == movement and movement.amount_cents == 120050
    assert movement.value_date == date(2026, 10, 20)
    assert "Nàutica" not in movement.concept  # sense el pagador (S-M09-03)
    assert AuditEntry.objects.filter(action=income.OTHER_INCOME_RECORDED).count() == 1

    listed = main_of(client.get(URL).content.decode())
    assert "Patrocini" in listed and "Nàutica Inventada SL" in listed and "1200,50" in listed


def test_a_donation_is_recorded_too(as_role):
    as_role(R.ADMINISTRATOR).post(URL, form(kind="donation", payer="Anònim", amount="50"))
    assert OtherIncome.objects.get().kind == "donation"


def test_a_grant_is_not_offered_and_is_refused(as_role):
    client = as_role(R.TREASURER)
    html = main_of(client.get(URL).content.decode())
    assert 'value="grant"' not in html
    response = client.post(URL, form(kind="grant"))
    assert response.status_code == 200
    assert not OtherIncome.objects.exists() and not Movement.objects.exists()


def test_a_closed_period_saves_nothing_and_says_why(as_role):
    Period.objects.create(starts_on=date(2026, 10, 1), ends_on=date(2026, 10, 31), status="closed")
    response = as_role(R.TREASURER).post(URL, form())
    assert response.status_code == 200
    assert not OtherIncome.objects.exists() and not Movement.objects.exists()
    assert "tancat" in main_of(response.content.decode())


def test_a_zero_amount_is_refused(as_role):
    response = as_role(R.TREASURER).post(URL, form(amount="0"))
    assert response.status_code == 200 and not OtherIncome.objects.exists()


@pytest.mark.parametrize("role", [R.PRESIDENT, R.BOARD, R.SECRETARY, R.COURSES_MANAGER])
def test_without_mg4_it_is_not_found(as_role, role):
    client = as_role(role)
    assert client.get(URL).status_code == 404
    assert client.post(URL, form()).status_code == 404
    assert not OtherIncome.objects.exists()
