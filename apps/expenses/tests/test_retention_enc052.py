"""ENC-052 (P-1075 A, decisió 130; RN-M09-31, CA-M09-38; T-M09-29): sis anys després de l'última
despesa, el nom i el NIF d'un proveïdor que és una persona passen a ser una referència. Apagat, no
es toca res. Només dades inventades."""

from datetime import date, datetime

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.core import business_settings
from apps.core.models import AuditEntry, Notice, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses import catalogues, retention, services, tasks
from apps.expenses.models import Expense, Supplier
from apps.expenses.tests.test_expenses import data, treasurer  # noqa: F401 (fixture)
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
DNI, NIE, CIF = "00000000T", "X0000000T", "B00000000"
OTHER_NIE = "Y0000000Z"
LAST_DAY = date(2032, 12, 31)  # d'una despesa del 2026
AFTER = date(2033, 1, 1)
S = Expense.Status


@pytest.fixture
def switched_on(settings):
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = True


@pytest.fixture
def supplier(treasurer):  # noqa: F811
    """`supplier(nif)`: un proveïdor amb una despesa tancada del 2026."""

    def make(tax_id=DNI, name="Anna Prova Inventada", year=2026, status=S.ANNULLED):
        supplier = Supplier.objects.create(name=name, tax_id=tax_id)
        when = date(year, 10, 15)
        expense = services.record_expense(by=treasurer, **data(supplier, invoice_date=when))
        touched = timezone.make_aware(datetime(year, 11, 1, 12))
        Expense.objects.filter(pk=expense.pk).update(status=status, updated_at=touched)
        return supplier

    return make


def names(supplier):
    supplier.refresh_from_db()
    return supplier.name, supplier.tax_id


@pytest.mark.parametrize(
    ("tax_id", "expected"),
    [
        (DNI, True), ("00.000.000-t", True), (NIE, True),
        (CIF, False), ("G-00000000", False),
        ("K0000000T", True), ("L-0000000-t", True), ("M0000000T", True),  # sense DNI ni NIE
        ("M0000000A", None), ("K000000T", None),
        ("00000000A", None), ("", None), ("ESB00000000", None), ("PROV-0001", None),
    ],
)  # fmt: skip
def test_a_person_is_known_by_the_format_of_the_document(tax_id, expected):
    assert retention.is_person(tax_id) is expected


def test_switched_off_changes_nothing(supplier, settings):
    anna = supplier()
    assert settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED is False  # el valor de sempre
    assert retention.destroy_expired(today=date(2099, 1, 1)) == 0
    assert names(anna) == ("Anna Prova Inventada", DNI)
    assert not Notice.objects.exists()


def test_ca_m09_38_after_the_term_name_and_tax_id_are_a_reference(supplier, switched_on):
    anna = supplier()
    before = Expense.objects.filter(supplier=anna).values().get()
    assert retention.destroy_expired(today=LAST_DAY) == 0
    assert names(anna) == ("Anna Prova Inventada", DNI)

    assert retention.destroy_expired(today=AFTER) == 1
    reference = f"PROV-{anna.pk:04d}"
    assert names(anna) == (reference, reference) and not anna.active
    # La despesa no canvia: ni l'import, ni les dates, ni el número de factura.
    assert Expense.objects.filter(supplier=anna).values().get() == before

    assert retention.destroy_expired(today=AFTER) == 0
    entry = AuditEntry.objects.get(action=retention.DESTROYED)
    assert entry.details == {
        "reference": reference, "retention_years": 6, "last_record_year": 2026,
    }  # fmt: skip
    written = str(AuditEntry.objects.filter(pk=entry.pk).values().get())
    assert "Anna" not in written and DNI not in written
    assert not Notice.objects.exists()


def test_only_expired_people_are_touched(supplier, switched_on):
    old = supplier()
    kept = {
        "una empresa": supplier(CIF, "Nàutica Inventada SL"),
        "una despesa més nova": supplier(NIE, "Pau Prova", year=2027),
        "una despesa per pagar": supplier(OTHER_NIE, "Laia Prova", status=S.TO_PAY),
        "cap despesa": Supplier.objects.create(name="Marta Prova", tax_id="M0000000T"),
    }
    before = {why: names(s) for why, s in kept.items()}
    assert retention.destroy_expired(today=AFTER) == 1
    assert names(old)[0].startswith("PROV-")
    assert {why: names(s) for why, s in kept.items()} == before


def test_the_last_expense_counts_and_so_does_closing_it_later(supplier, switched_on, treasurer):  # noqa: F811
    anna, closed_later = supplier(), supplier(NIE, "Pau Prova")
    recent = data(anna, invoice_date=date(2027, 1, 2), invoice_number="F-2027-1")
    expense = services.record_expense(by=treasurer, **recent)
    later = timezone.make_aware(datetime(2027, 1, 2, 12))
    Expense.objects.filter(pk=expense.pk).update(status=S.ANNULLED, updated_at=later)
    Expense.objects.filter(supplier=closed_later).update(updated_at=later)
    assert retention.destroy_expired(today=AFTER) == 0
    assert retention.destroy_expired(today=date(2034, 1, 1)) == 2


def test_the_term_is_the_setting_of_the_economic_records(supplier, switched_on, make_admin):  # noqa: F811
    supplier()
    admin = make_admin(Role.Code.ADMINISTRATOR)
    business_settings.change("core.locked_data_retention_years", 7, admin, "Prova inventada")
    assert retention.destroy_expired(today=AFTER) == 0
    assert retention.destroy_expired(today=date(2034, 1, 1)) == 1


def test_an_unknown_document_is_kept_and_counted_once(supplier, switched_on, treasurer):  # noqa: F811
    unknown = [supplier("", "Sense Document"), supplier("FR123", "Document Estranger")]
    before = [names(s) for s in unknown]
    for _day in range(2):  # l'endemà no es repeteix el mateix avís
        assert retention.destroy_expired(today=AFTER) == 0
    assert [names(s) for s in unknown] == before
    notice = Notice.objects.get(account=treasurer)
    assert notice.text.startswith("2 proveïdors amb el termini de conservació vençut")
    assert "Document" not in notice.text
    assert notice.url == reverse("administration:expense_catalogues")
    told = AuditEntry.objects.get(action="locked_data.kept_notified", target_id=str(treasurer.pk))
    assert told.actor_origin == "expenses.destroy_expired_identities"
    assert told.details == {"kind": "expenses.supplier", "ids": [s.pk for s in unknown]}


def test_the_daily_task_runs_it(supplier, switched_on, monkeypatch):
    anna = supplier()
    real = timezone.localdate
    monkeypatch.setattr(timezone, "localdate", lambda *args: real(*args) if args else AFTER)
    tasks.destroy_expired_identities(0)
    assert names(anna)[0].startswith("PROV-")


def test_two_records_with_the_same_tax_id_wait_for_the_last_expense_of_both(supplier, switched_on):
    old, recent = supplier(), supplier("00.000.000-t", "Anna Prova I.", year=2029)
    assert retention.destroy_expired(today=AFTER) == 0
    assert names(old) == ("Anna Prova Inventada", DNI)
    assert retention.destroy_expired(today=date(2036, 1, 1)) == 2
    assert names(old)[0] != names(recent)[0]


def test_a_record_that_fails_does_not_stop_the_others(supplier, switched_on, caplog):
    wrong, right = supplier(NIE, "Pau Prova"), supplier()
    # El formulari l'accepta, i l'any 9999 més el termini no és cap data.
    Expense.objects.filter(supplier=wrong).update(invoice_date=date(9999, 5, 10))
    assert retention.destroy_expired(today=AFTER) == 1
    assert names(wrong) == ("Pau Prova", NIE) and names(right)[0].startswith("PROV-")
    assert f"proveïdor {wrong.pk}" in caplog.text
    assert "Pau Prova" not in caplog.text and NIE not in caplog.text


def test_a_destroyed_supplier_cannot_be_written_again(supplier, switched_on, treasurer):  # noqa: F811
    anna = supplier()
    retention.destroy_expired(today=AFTER)
    before = names(anna)
    with pytest.raises(ValidationError, match="crea'n un de nou"):
        catalogues.update(anna, by=treasurer, name="Anna Prova", tax_id=DNI)
    with pytest.raises(ValidationError, match="crea'n un de nou"):
        catalogues.set_active(anna, True, by=treasurer)

    browser, url = client_for(treasurer), reverse("administration:expense_catalogues")
    page = browser.get(url).content.decode()
    assert "Dades destruïdes" in page and f"?edita=p{anna.pk}" not in page
    post = {"classe": "proveidor", "id": anna.pk, "actiu": "1"}  # una pestanya oberta d'abans
    assert "crea&#x27;n un de nou" in browser.post(url, post, follow=True).content.decode()
    assert names(anna) == before and not anna.active

    new = catalogues.create(Supplier, by=treasurer, name="Anna Prova", tax_id=DNI)
    assert new.active and f"?edita=p{new.pk}" in browser.get(url).content.decode()
