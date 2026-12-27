"""ENC-009 (c), D-16 i P-M09-B: repartir una despesa entre activitats des de la fitxa (MG3). El
sistema proposa els imports (per participants o a parts iguals) i el tresorer els confirma o els
corregeix; la suma no passa de l'import (CA-M09-06). Sense MG3, «no trobat». Dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses import allocation, services
from apps.expenses.models import Expense, ExpenseAllocation
from apps.expenses.tests.test_allocation import expense, outing

pytestmark = pytest.mark.django_db
R = Role.Code
M = ExpenseAllocation.Method


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    def login(role):
        return login_as(make_admin(role), AREA_ADMIN)

    return login


@pytest.fixture
def setup(make_admin):  # noqa: F811
    treasurer, manager = make_admin(R.TREASURER), make_admin(R.COURSES_MANAGER)
    first, second = outing(manager, 12, present=10), outing(manager, 20, present=15)
    return expense(treasurer, 50000), first, second


def url(spent, **query):
    base = reverse("administration:expense_allocate", args=[spent.pk])
    return base + ("?" + "&".join(f"{k}={v}" for k, v in query.items()) if query else "")


def chosen(*activities):
    return "&activitats=".join(str(a.pk) for a in activities)


def test_the_route_is_under_the_expense(setup):
    spent = setup[0]
    assert url(spent) == f"/gestio/despeses/{spent.pk}/reparteix/"


def test_the_system_proposes_by_attendees_and_the_treasurer_confirms(as_role, setup):
    spent, first, second = setup
    client = as_role(R.TREASURER)
    html = main_of(client.get(url(spent, activitats=chosen(first, second), criteri="participants"))
                   .content.decode())  # fmt: skip
    assert 'value="200,00"' in html and 'value="300,00"' in html  # CA-M09-04

    response = client.post(url(spent), {
        "criteri": "participants", "activitats": [first.pk, second.pk],
        f"import-{first.pk}": "200,00", f"import-{second.pk}": "300,00",
    })  # fmt: skip
    assert response.status_code == 303
    rows = ExpenseAllocation.objects.filter(expense=spent)
    assert {(r.activity_id, r.amount_cents, r.method) for r in rows} == {
        (first.pk, 20000, M.PARTICIPANTS),
        (second.pk, 30000, M.PARTICIPANTS),
    }
    assert AuditEntry.objects.filter(action=allocation.ALLOCATED).count() == 1
    page = client.get(reverse("administration:expense", args=[spent.pk]))
    detail = main_of(page.content.decode())
    assert "Repartiment entre activitats" in detail and first.title in detail


def test_corrected_amounts_are_saved_by_hand(as_role, setup):
    spent, first, second = setup
    as_role(R.TREASURER).post(url(spent), {
        "criteri": "equal", "activitats": [first.pk, second.pk],
        f"import-{first.pk}": "100,00", f"import-{second.pk}": "50,00",
    })  # fmt: skip
    rows = ExpenseAllocation.objects.filter(expense=spent)
    assert {(r.amount_cents, r.method) for r in rows} == {(10000, M.MANUAL), (5000, M.MANUAL)}


def test_ca_m09_06_more_than_the_amount_is_refused(as_role, setup):
    spent, first, second = setup
    response = as_role(R.TREASURER).post(url(spent), {
        "criteri": "manual", "activitats": [first.pk, second.pk],
        f"import-{first.pk}": "400,00", f"import-{second.pk}": "100,01",
    })  # fmt: skip
    assert response.status_code == 200
    assert "La suma dels repartiments passa de l&#x27;import" in main_of(response.content.decode())
    assert not ExpenseAllocation.objects.exists()


def test_enc_163_a_zero_part_is_refused_in_plain_words(as_role, setup):
    spent, first, second = setup
    response = as_role(R.TREASURER).post(url(spent), {
        "criteri": "manual", "activitats": [first.pk, second.pk],
        f"import-{first.pk}": "400,00", f"import-{second.pk}": "0",
    })  # fmt: skip
    page = main_of(response.content.decode())
    assert "Cada activitat ha de rebre un import més gran que zero." in page
    assert "cèntims" not in page and not ExpenseAllocation.objects.exists()


def test_an_annulled_expense_offers_nothing(as_role, setup):
    spent, first, _second = setup
    services.annul(spent, reason="Duplicada", by=spent.recorded_by)
    client = as_role(R.TREASURER)
    assert "Reparteix entre activitats" not in main_of(
        client.get(reverse("administration:expense", args=[spent.pk])).content.decode()
    )
    response = client.post(url(spent), {"criteri": "equal", "activitats": [first.pk],
                                        f"import-{first.pk}": "500,00"})  # fmt: skip
    assert response.status_code == 200 and not ExpenseAllocation.objects.exists()
    assert Expense.objects.get(pk=spent.pk).status == "annulled"


@pytest.mark.parametrize("role", [R.PRESIDENT, R.BOARD, R.COURSES_MANAGER, R.SECRETARY])
def test_without_mg3_it_is_not_found(as_role, setup, role):
    spent, first, _second = setup
    client = as_role(role)
    assert client.get(url(spent)).status_code == 404
    response = client.post(url(spent), {"criteri": "equal", "activitats": [first.pk],
                                        f"import-{first.pk}": "500,00"})  # fmt: skip
    assert response.status_code == 404 and not ExpenseAllocation.objects.exists()
