"""ENC-101 (P-1235 A, decisió 132; RN-M09-31): sis anys després, el pagador d'«Altres ingressos»
passa a ser una referència. Apagat, no es toca res. Només dades inventades."""

from datetime import date, datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core.models import AuditEntry, Department
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses import income, retention, tasks
from apps.expenses.models import OtherIncome
from apps.expenses.tests.test_income import treasurer  # noqa: F401 (fixture)
from apps.expenses.tests.test_retention_enc052 import switched_on  # noqa: F401 (fixture)
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
LAST_DAY, AFTER = date(2032, 12, 31), date(2033, 1, 1)
NAME = "Anna Prova Inventada"


def record(by, kind, payer):
    return income.record_other_income(
        kind=kind,
        payer=payer,
        amount_cents=5000,
        account=TreasuryAccount.objects.get(name="Banc principal"),
        value_date=date(2026, 10, 15),
        department=Department.objects.get(name="General"),
        by=by,
    )


@pytest.fixture
def on(monkeypatch):
    """`on(any)`: el que es registri a partir d'ara porta una data d'aquell any."""

    def set_year(year):
        moment = timezone.make_aware(datetime(year, 11, 1, 12))
        monkeypatch.setattr(timezone, "now", lambda: moment)

    return set_year


@pytest.fixture
def incomes(treasurer, on):  # noqa: F811
    on(2026)
    kinds = OtherIncome.Kind
    return (
        record(treasurer, kinds.DONATION, NAME),
        record(treasurer, kinds.SPONSORSHIP, "Empresa Inventada"),
    )


def payers():
    return list(OtherIncome.objects.order_by("pk").values_list("payer", flat=True))


def test_switched_off_changes_nothing(incomes):
    assert retention.destroy_payers(today=date(2099, 1, 1)) == 0
    assert payers() == [NAME, "Empresa Inventada"]


def test_after_the_term_the_payer_is_a_reference_and_the_rest_stays(
    incomes, switched_on, treasurer  # noqa: F811
):  # fmt: skip
    rest = [field.name for field in OtherIncome._meta.fields if field.name != "payer"]
    before = list(OtherIncome.objects.order_by("pk").values(*rest))
    assert retention.destroy_payers(today=LAST_DAY) == 0
    assert retention.destroy_payers(today=AFTER) == 2
    assert payers() == [one.reference for one in incomes]
    assert incomes[0].reference == f"PAG-{incomes[0].pk:04d}"
    assert list(OtherIncome.objects.order_by("pk").values(*rest)) == before
    entries = AuditEntry.objects.filter(action=retention.PAYER_DESTROYED)
    assert [e.details for e in entries.order_by("pk")] == [
        {"reference": i.reference, "retention_years": 6, "last_record_year": 2026} for i in incomes
    ]
    assert NAME not in str(list(AuditEntry.objects.values()))
    assert retention.destroy_payers(today=AFTER) == 0  # idempotent
    page = client_for(treasurer).get(reverse("administration:other_income"))
    assert incomes[0].reference in page.content.decode() and NAME not in page.content.decode()


def test_a_later_reversal_starts_the_term_again(incomes, switched_on, treasurer, on):  # noqa: F811
    on(2028)
    treasury.reverse(incomes[0].movement, reason="Error", by=treasurer)
    assert retention.destroy_payers(today=AFTER) == 1
    assert payers() == [NAME, incomes[1].reference]
    assert retention.destroy_payers(today=date(2035, 1, 1)) == 1


def test_the_daily_task_runs_it(monkeypatch):
    called = []
    for name in ("destroy_expired", "destroy_payers", "destroy_documents"):
        monkeypatch.setattr(retention, name, lambda name=name: called.append(name))
    tasks.destroy_expired_identities(0)
    assert "destroy_payers" in called
