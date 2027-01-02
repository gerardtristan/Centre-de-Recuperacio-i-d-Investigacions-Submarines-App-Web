"""ENC-107: un ajut repartit entre dos departaments justifica les despeses de tots dos (P-1247 A,
decisió 132; RN-M09A-10; L-M09-05). Un departament hi entra mentre té un ingrés no anul·lat
d'aquell ajut. Només dades inventades."""

import re
from datetime import date

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Department
from apps.core.tests.conftest import main_of
from apps.grants import income, package
from apps.grants import justification as j
from apps.grants.models import GrantApplication, GrantExpenseLink
from apps.grants.tests.test_actions_m09a20 import submitted_for
from apps.grants.tests.test_justification import expense
from apps.grants.tests.test_package_10a import granted, linked  # noqa: F401 (fixture)
from apps.grants.tests.test_resolution import grant, submitted  # noqa: F401 (fixture)
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount

pytestmark = pytest.mark.django_db
REASON = "El seu departament no té cap ingrés d'aquest ajut"


@pytest.fixture
def diving():
    return Department.objects.create(name="Fons marí")


def receive(application, by, department):
    bank = TreasuryAccount.objects.get(name="Banc principal")
    return income.record_grant_income(
        application, amount_cents=90000, account=bank, value_date=date(2026, 12, 1),
        department=department, by=by,
    )  # fmt: skip


def test_the_expenses_of_a_department_with_an_income_can_be_linked(granted, treasurer, diving):  # noqa: F811
    item = expense(treasurer, department=diving)
    assert item not in j.eligible_expenses(granted)
    with pytest.raises(j.ExpenseOutOfScope):  # encara no hi ha cap ingrés seu
        j.link_expense(granted, item, 1000, by=treasurer)
    receive(granted, treasurer, diving)
    receive(granted, treasurer, diving)  # bestreta i saldo: surt un sol cop
    own = expense(treasurer, number="F-2")
    assert sorted(e.pk for e in j.eligible_expenses(granted)) == [item.pk, own.pk]
    assert j.link_expense(granted, item, 1000, by=treasurer).amount_cents == 1000
    j.link_expense(granted, own, 1000, by=treasurer)

    third = expense(treasurer, number="F-3", department=Department.objects.create(name="Escola"))
    with pytest.raises(j.ExpenseOutOfScope):
        j.link_expense(granted, third, 1000, by=treasurer)


def test_the_income_of_another_grant_does_not_count(granted, treasurer, diving, call, general):  # noqa: F811
    other = grant(submitted_for(call, treasurer, general, treasurer.person), treasurer)
    receive(other, treasurer, diving)
    item = expense(treasurer, department=diving)
    assert item not in j.eligible_expenses(granted)
    with pytest.raises(j.ExpenseOutOfScope):
        j.link_expense(granted, item, 1000, by=treasurer)


def test_the_eligible_period_still_applies(granted, treasurer, diving):  # noqa: F811
    receive(granted, treasurer, diving)
    granted.call.eligible_expenses_from = date(2027, 5, 11)
    granted.call.save()
    with pytest.raises(j.ExpenseOutOfScope):  # és del 10/5
        j.link_expense(granted, expense(treasurer, department=diving), 1000, by=treasurer)


def test_an_annulled_income_takes_the_expense_out_of_the_next_package(
    granted,  # noqa: F811
    treasurer,
    diving,
):
    """La despesa ja lligada no es dona de baixa sola: surt a «excloses» amb el motiu, i torna a
    entrar si l'ingrés es registra bé. Un paquet ja enviat no canvia."""
    received = receive(granted, treasurer, diving)
    own = linked(granted, treasurer, 50000, "F-1")
    second = linked(granted, treasurer, 24000, "F-2", department=diving)
    first = package.build_package(granted, treasurer)
    package.submit_package_version(granted, first, sent_on=date(2027, 6, 1), by=treasurer)
    assert [i["expense"] for i in first.items] == [own.pk, second.pk]

    treasury.reverse(received.movement, reason="Import equivocat (inventat).", by=treasurer)
    first.refresh_from_db()
    assert first.totals["included_cents"] == 74000
    GrantApplication.objects.filter(pk=granted.pk).update(status="granted")
    again = package.build_package(granted, treasurer)
    assert again.excluded == [{"expense": second.pk, "amount_cents": 24000, "reason": REASON}]
    assert [i["expense"] for i in again.items] == [own.pk]
    assert GrantExpenseLink.objects.filter(removed_at__isnull=True).count() == 2
    late = expense(treasurer, number="F-3", department=diving)
    assert late not in j.eligible_expenses(granted)
    with pytest.raises(j.ExpenseOutOfScope):
        j.link_expense(granted, late, 1000, by=treasurer)

    receive(granted, treasurer, diving)
    assert package.build_package(granted, treasurer).excluded == []


def test_the_screen_offers_it_and_the_server_checks_it(granted, treasurer, diving, login_as):  # noqa: F811
    receive(granted, treasurer, diving)
    item = expense(treasurer, department=diving)
    third = expense(treasurer, number="F-3", department=Department.objects.create(name="Escola"))
    client = login_as(treasurer, AREA_ADMIN)
    url = reverse("administration:grant_application", args=[granted.pk])
    html = main_of(client.get(url).content.decode())
    # Només el camp de la despesa: el número d'un departament pot ser el mateix.
    offered = re.search(r'<select name="expense".*?</select>', html, re.DOTALL)[0]
    assert f'value="{item.pk}"' in offered and f'value="{third.pk}"' not in offered
    for expense_id in (third.pk, item.pk):
        client.post(url, {"action": "link", "expense": expense_id, "amount_cents": "60"})
    assert [link.expense for link in granted.expense_links.all()] == [item]
