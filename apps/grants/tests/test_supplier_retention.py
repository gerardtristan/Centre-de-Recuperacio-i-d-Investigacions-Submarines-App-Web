"""El nom i el NIF d'un proveïdor amb una despesa lligada a un ajut obert s'esperen, encara que hagi
vençut el termini: el paquet de justificació es torna a generar (RN-M09-31, decisió 130). Després,
el termini compta des que l'ajut es tanca o es denega (P-1232 B, decisió 131). Només dades
inventades."""

from datetime import date, datetime

import pytest
from django.db.models import QuerySet
from django.utils import timezone

from apps.expenses import retention, services
from apps.expenses.models import Expense, Supplier
from apps.grants import justification
from apps.grants.models import ApplicationTransition, GrantApplication, GrantExpenseLink
from apps.grants.tests.test_package_10a import granted, linked  # noqa: F401 (fixture)
from apps.grants.tests.test_resolution import submitted  # noqa: F401 (fixture)
from apps.treasury.models import TreasuryAccount

pytestmark = pytest.mark.django_db
AFTER = date(2034, 1, 1)


@pytest.fixture
def anna(granted, treasurer, settings):  # noqa: F811
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = True
    anna = Supplier.objects.create(name="Anna Prova Inventada", tax_id="00000000T")
    paid(linked(granted, treasurer, 50000, "F-1", supplier=anna), treasurer)
    return anna


def paid(item, by, year=2027):
    account = TreasuryAccount.objects.filter(active=True).first()
    services.pay(item, account=account, value_date=timezone.localdate(), by=by)
    when = timezone.make_aware(datetime(year, 6, 1, 12))
    Expense.objects.filter(pk=item.pk).update(updated_at=when)


def finish(application, by, status="closed", year=2027):
    """L'estat i la seva transició, totes amb la data d'aquell any."""
    ApplicationTransition.objects.create(
        application=application, from_status=application.status, to_status=status, actor=by
    )
    GrantApplication.objects.filter(pk=application.pk).update(status=status)
    # Sense el gestor del model, que rebutja `update`.
    QuerySet(ApplicationTransition).filter(application=application).update(
        at=timezone.make_aware(datetime(year, 9, 1, 12))
    )


@pytest.mark.parametrize("status", ["closed", "denied"])
def test_an_open_application_keeps_the_supplier_and_a_finished_one_does_not(
    anna,
    granted,  # noqa: F811
    treasurer,
    status,
):
    """P-1232 B: denegada, encara que ningú no l'hagi tancada, tampoc no fa esperar."""
    assert retention.destroy_expired(today=date(2099, 1, 1)) == 0
    anna.refresh_from_db()
    assert anna.name == "Anna Prova Inventada"
    finish(granted, treasurer, status)
    assert retention.destroy_expired(today=AFTER) == 1


@pytest.mark.parametrize("status", ["closed", "denied"])
def test_p1232_the_six_years_count_from_the_end_of_the_application(
    anna,
    granted,  # noqa: F811
    treasurer,
    status,
):
    finish(granted, treasurer, status, year=2030)  # l'última despesa és del 2027
    assert retention.destroy_expired(today=date(2036, 12, 31)) == 0
    assert retention.destroy_expired(today=date(2037, 1, 1)) == 1


def test_p1232_a_later_expense_counts_more_than_the_end_of_the_application(
    anna,
    granted,  # noqa: F811
    treasurer,
):
    finish(granted, treasurer, year=2025)
    assert retention.destroy_expired(today=date(2033, 12, 31)) == 0
    assert retention.destroy_expired(today=AFTER) == 1


def test_an_expense_no_longer_linked_does_not_wait(anna, treasurer):
    justification.unlink_expense(GrantExpenseLink.objects.get(), by=treasurer)
    assert retention.destroy_expired(today=AFTER) == 1
