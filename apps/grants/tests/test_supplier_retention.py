"""El nom i el NIF d'un proveïdor amb una despesa lligada a un ajut obert s'esperen, encara que hagi
vençut el termini: el paquet de justificació es torna a generar (RN-M09-31, decisió 130). Només
dades inventades."""

from datetime import date, datetime

import pytest
from django.utils import timezone

from apps.expenses import retention, services
from apps.expenses.models import Expense, Supplier
from apps.grants import justification
from apps.grants.models import GrantApplication, GrantExpenseLink
from apps.grants.tests.test_package_10a import granted, linked  # noqa: F401 (fixture)
from apps.grants.tests.test_resolution import submitted  # noqa: F401 (fixture)
from apps.treasury.models import TreasuryAccount

pytestmark = pytest.mark.django_db
AFTER = date(2034, 1, 1)


@pytest.fixture
def anna(granted, treasurer, settings):  # noqa: F811
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = True
    anna = Supplier.objects.create(name="Anna Prova Inventada", tax_id="00000000T")
    item = linked(granted, treasurer, 50000, "F-1", supplier=anna)
    paid = timezone.make_aware(datetime(2027, 6, 1, 12))
    account = TreasuryAccount.objects.filter(active=True).first()
    services.pay(item, account=account, value_date=timezone.localdate(), by=treasurer)
    Expense.objects.filter(pk=item.pk).update(updated_at=paid)
    return anna


def test_an_open_application_keeps_the_supplier_and_a_closed_one_does_not(anna, granted):  # noqa: F811
    assert retention.destroy_expired(today=AFTER) == 0
    anna.refresh_from_db()
    assert anna.name == "Anna Prova Inventada"
    GrantApplication.objects.filter(pk=granted.pk).update(status="closed")
    assert retention.destroy_expired(today=AFTER) == 1


def test_an_expense_no_longer_linked_does_not_wait(anna, treasurer):
    justification.unlink_expense(GrantExpenseLink.objects.get(), by=treasurer)
    assert retention.destroy_expired(today=AFTER) == 1
