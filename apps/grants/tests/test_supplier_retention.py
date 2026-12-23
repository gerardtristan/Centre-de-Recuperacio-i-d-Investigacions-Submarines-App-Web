"""El nom i el NIF d'un proveïdor amb una despesa lligada a un ajut obert s'esperen, encara que hagi
vençut el termini: el paquet de justificació es torna a generar (RN-M09-31, decisió 130). Després,
el termini compta des que l'ajut es tanca o es denega, i també es destrueixen els paquets
(P-1232 B i P-1211 A, decisió 131). Només dades inventades."""

from datetime import date, datetime

import pytest
from django.core.files.storage import storages
from django.db.models import QuerySet
from django.urls import reverse
from django.utils import timezone

from apps.core import files
from apps.core.models import PrivateFile
from apps.expenses import retention, services
from apps.expenses.models import Expense, Supplier
from apps.grants import justification, package, tasks
from apps.grants import retention as package_retention
from apps.grants.models import ApplicationTransition, GrantApplication, GrantExpenseLink
from apps.grants.tests.test_justification import expense
from apps.grants.tests.test_package_10a import granted, linked  # noqa: F401 (fixture)
from apps.grants.tests.test_resolution import submitted  # noqa: F401 (fixture)
from apps.treasury.models import TreasuryAccount
from apps.treasury.tests.test_views import client_for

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


def is_stored(built):
    built.file.refresh_from_db()
    return built.file.deleted_at is None and storages["private"].exists(built.file.storage_key)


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


# --- Els paquets de justificació (P-1211 A) ------------------------------------------------------


def test_p1211_the_package_goes_with_the_last_name_in_it(anna, granted, treasurer):  # noqa: F811
    """Un altre tercer del paquet encara té termini: el paquet s'espera, els documents no."""
    pau = Supplier.objects.create(name="Pau Prova", tax_id="X0000000T")
    paid(linked(granted, treasurer, 1000, "F-2", supplier=pau), treasurer)
    built = package.build_package(granted, treasurer)
    assert built.totals["included"] == 2
    finish(granted, treasurer)
    Expense.objects.filter(supplier=pau).update(
        updated_at=timezone.make_aware(datetime(2029, 6, 1, 12))
    )
    assert retention.destroy_expired(today=AFTER) == 1
    assert retention.destroy_documents(today=AFTER) == 4
    assert package_retention.destroy_expired_packages(today=AFTER) == 0 and is_stored(built)

    later = date(2036, 1, 1)
    assert package_retention.destroy_expired_packages(today=later) == 0  # el nom hi és encara
    assert retention.destroy_expired(today=later) == 1
    before = type(built).objects.filter(pk=built.pk).values().get()
    assert package_retention.destroy_expired_packages(today=later) == 1 and not is_stored(built)
    assert type(built).objects.filter(pk=built.pk).values().get() == before
    assert package_retention.destroy_expired_packages(today=later) == 0


def test_p1211_a_company_in_the_package_waits_for_its_own_expenses_there(
    anna,
    granted,  # noqa: F811
    treasurer,
):
    boats = Supplier.objects.create(name="Vaixells Inventats SL", tax_id="B00000000")
    paid(linked(granted, treasurer, 1000, "F-2", supplier=boats), treasurer, year=2028)
    built = package.build_package(granted, treasurer)
    finish(granted, treasurer)
    retention.destroy_expired(today=AFTER)
    assert package_retention.destroy_expired_packages(today=AFTER) == 0
    expense(
        treasurer, amount=1000, number="F-3", supplier=boats
    )  # de fora del paquet: no hi fa res
    assert package_retention.destroy_expired_packages(today=date(2035, 1, 1)) == 1
    assert not is_stored(built)
    boats.refresh_from_db()
    assert boats.name == "Vaixells Inventats SL"


def test_p1211_the_package_waits_for_the_end_of_the_application(anna, granted, treasurer):  # noqa: F811
    """La despesa ja no hi és lligada i el nom ha marxat, però el paquet és d'un ajut obert."""
    built = package.build_package(granted, treasurer)
    justification.unlink_expense(GrantExpenseLink.objects.get(), by=treasurer)
    assert retention.destroy_expired(today=AFTER) == 1
    assert package_retention.destroy_expired_packages(today=date(2099, 1, 1)) == 0
    finish(granted, treasurer, year=2030)
    assert package_retention.destroy_expired_packages(today=date(2036, 12, 31)) == 0
    assert package_retention.destroy_expired_packages(today=date(2037, 1, 1)) == 1
    assert not is_stored(built)


def test_p1211_switched_off_or_failing_the_package_stays(
    anna,
    granted,  # noqa: F811
    treasurer,
    settings,
    monkeypatch,
    caplog,
):
    first, second = (package.build_package(granted, treasurer) for _n in range(2))
    finish(granted, treasurer)
    retention.destroy_expired(today=AFTER)
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = False
    assert package_retention.destroy_expired_packages(today=AFTER) == 0 and is_stored(first)
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = True
    real = files.destroy

    def broken(file, **kwargs):
        if file == first.file:
            raise OSError("Prova")
        real(file, **kwargs)

    monkeypatch.setattr(files, "destroy", broken)
    assert package_retention.destroy_expired_packages(today=AFTER) == 1
    assert is_stored(first) and not is_stored(second)
    assert f"justificació {first.pk}" in caplog.text


def test_the_screens_say_the_document_was_destroyed(anna, granted, treasurer):  # noqa: F811
    built = package.build_package(granted, treasurer)
    browser = client_for(treasurer)
    urls = [
        reverse(f"administration:{name}", args=[granted.pk])
        for name in ("grant_justification", "grant_application")
    ]
    for url in urls:
        assert "Document destruït" not in browser.get(url).content.decode()
    PrivateFile.objects.exclude(kind="grant_resolution").update(deleted_at=timezone.now())
    justified, sheet = (browser.get(url).content.decode() for url in urls)
    assert "Document destruït" in justified and "Descarrega el ZIP" not in justified
    assert sheet.count("Document destruït") == 1 and "Comprovant del banc<span" not in sheet
    # I si algú el torna a generar, la despesa queda fora amb el motiu.
    again = package.build_package(granted, treasurer, confirmed_empty=True)
    assert again.excluded[0]["reason"] == "Document destruït" and built.pk != again.pk


def test_the_daily_task_runs_it(monkeypatch):
    called = []
    monkeypatch.setattr(package_retention, "destroy_expired_packages", lambda: called.append(1))
    tasks.destroy_expired_packages(0)
    assert called == [1]
