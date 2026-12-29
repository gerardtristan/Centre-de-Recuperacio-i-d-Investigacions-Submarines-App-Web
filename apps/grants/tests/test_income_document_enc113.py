"""ENC-113 (P-1264 A, decisió 133; RN-M09-31): el document d'un «Altre ingrés» es destrueix passat
el termini legal. El d'un ajut és la resolució, i espera que la sol·licitud es tanqui (P-1232 B).
Apagat, no es toca res. Només dades i fitxers inventats."""

from datetime import date, datetime

import pytest
from django.core.files.storage import storages
from django.urls import reverse
from django.utils import timezone

from apps.core import files
from apps.core.models import AuditEntry, Department, PrivateFile
from apps.expenses import income, retention, tasks
from apps.expenses.models import OtherIncome
from apps.grants.tests.test_package_10a import granted  # noqa: F401 (fixture)
from apps.grants.tests.test_resolution import submitted  # noqa: F401 (fixture)
from apps.grants.tests.test_second_department_enc107 import receive
from apps.grants.tests.test_supplier_retention import finish
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
AFTER = date(2033, 1, 1)  # d'un ingrés del 2026


@pytest.fixture
def in_year(monkeypatch):
    """`in_year(any)`: el que es registri a partir d'ara porta una data d'aquell any."""

    def set_year(year):
        moment = timezone.make_aware(datetime(year, 12, 10, 12))
        monkeypatch.setattr(timezone, "now", lambda: moment)

    return set_year


@pytest.fixture
def on(settings):
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = True


def is_stored(file):
    file.refresh_from_db()
    return file.deleted_at is None and storages["private"].exists(file.storage_key)


@pytest.fixture
def donation(treasurer, in_year):
    """Un donatiu del 2026 amb el seu contracte."""
    in_year(2026)
    document = files.store(
        b"%PDF-1.7\n%inventat\n", owner=treasurer.person, kind=PrivateFile.Kind.GRANT_RESOLUTION,
        content_type="application/pdf", download_name="contracte.pdf",
    )  # fmt: skip
    return income.record_other_income(
        kind=OtherIncome.Kind.DONATION, payer="Anna Prova Inventada", amount_cents=5000,
        account=TreasuryAccount.objects.get(name="Banc principal"), value_date=date(2026, 12, 1),
        department=Department.objects.get(name="General"), document_file=document, by=treasurer,
    )  # fmt: skip


def test_switched_off_the_document_stays(donation, settings):
    assert settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED is False  # el valor de sempre
    assert retention.destroy_income_documents(today=date(2099, 1, 1)) == 0
    assert is_stored(donation.document_file)


def test_after_the_term_only_the_document_goes(donation, on):
    before = OtherIncome.objects.values().get()
    assert retention.destroy_income_documents(today=date(2032, 12, 31)) == 0
    assert retention.destroy_income_documents(today=AFTER) == 1
    assert not is_stored(donation.document_file)
    assert OtherIncome.objects.values().get() == before
    entry = AuditEntry.objects.get(action="files.deleted")
    assert entry.target_id == str(donation.document_file_id)
    assert retention.destroy_income_documents(today=AFTER) == 0  # idempotent


def test_a_later_reversal_starts_the_term_again(donation, on, treasurer, in_year):
    in_year(2028)
    treasury.reverse(donation.movement, reason="Error (inventat)", by=treasurer)
    assert retention.destroy_income_documents(today=date(2034, 12, 31)) == 0
    assert retention.destroy_income_documents(today=date(2035, 1, 1)) == 1


def test_if_the_storage_fails_the_document_is_tried_again(donation, on, monkeypatch, caplog):
    storage, real = storages["private"], storages["private"].delete

    def broken(name):
        raise OSError("Prova")

    monkeypatch.setattr(storage, "delete", broken)
    assert retention.destroy_income_documents(today=AFTER) == 0
    assert is_stored(donation.document_file) and "Anna" not in caplog.text
    assert f"ingrés {donation.document_file_id}" in caplog.text
    monkeypatch.setattr(storage, "delete", real)
    assert retention.destroy_income_documents(today=AFTER) == 1


def test_the_resolution_of_a_grant_waits_for_its_end_and_for_the_last_income(
    granted, treasurer, on, in_year  # noqa: F811
):  # fmt: skip
    in_year(2026)
    general = Department.objects.get(name="General")
    receive(granted, treasurer, general)
    resolution = granted.resolution_file
    assert retention.destroy_income_documents(today=date(2099, 1, 1)) == 0  # l'ajut és obert
    in_year(2028)
    receive(granted, treasurer, general)  # el saldo, amb la mateixa resolució
    finish(granted, treasurer, year=2027)
    assert retention.destroy_income_documents(today=date(2034, 12, 31)) == 0
    finish(granted, treasurer, year=2030)
    assert retention.destroy_income_documents(today=date(2036, 12, 31)) == 0
    url = reverse("administration:grant_application", args=[granted.pk])
    browser = client_for(treasurer)
    page = browser.get(url).content.decode()
    assert "Descarrega la resolució" in page and "Document destruït" not in page

    assert retention.destroy_income_documents(today=date(2037, 1, 1)) == 1
    resolution.refresh_from_db()  # a les proves no té contingut desat
    assert resolution.deleted_at is not None
    page = browser.get(url).content.decode()
    assert "Descarrega la resolució" not in page and "Document destruït" in page
    assert browser.get(
        reverse("administration:private_file", args=[resolution.pk])
    ).status_code == 404  # fmt: skip


def test_a_resolution_without_any_income_is_not_of_this_service(granted, treasurer, on):  # noqa: F811
    finish(granted, treasurer, "denied", year=2026)
    assert retention.destroy_income_documents(today=date(2099, 1, 1)) == 0
    granted.resolution_file.refresh_from_db()
    assert granted.resolution_file.deleted_at is None


def test_the_daily_task_runs_it(monkeypatch):
    called = []
    for name in ("destroy_expired", "destroy_payers", "destroy_documents"):
        monkeypatch.setattr(retention, name, lambda: None)
    monkeypatch.setattr(retention, "destroy_income_documents", lambda: called.append(1))
    tasks.destroy_expired_identities(0)
    assert called == [1]
