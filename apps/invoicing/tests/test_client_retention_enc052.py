"""ENC-052 (P-1075 A, decisió 130; RN-M09-31): el nom i el NIF del client d'una factura feta a mà,
si és una persona, passen a ser una referència sis anys després de la seva última factura. Només
dades inventades."""

import datetime

import pytest
from django.core.files.storage import storages

from apps.core import files
from apps.core.models import AuditEntry, Notice
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.invoicing import retention, services, tasks
from apps.invoicing.models import Invoice
from apps.invoicing.tests.test_facturacio_enc033 import LINES, failed_invoice, treasurer  # noqa: F401
from apps.invoicing.tests.test_invoices import enabled, fresh  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
DNI, CIF = "00000000T", "B00000000"
AFTER = datetime.date(2033, 1, 1)


@pytest.fixture
def switched_on(settings):
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = True


@pytest.fixture
def invoice(enabled, treasurer):  # noqa: F811
    def make(tax_id=DNI, name="Anna Prova", issued_on=datetime.date(2026, 11, 3)):
        invoice = services.issue_manual(
            customer_name=name, customer_tax_id=tax_id, lines=LINES, by=treasurer
        )
        assert invoice.status == Invoice.Status.ISSUED
        Invoice.objects.filter(pk=invoice.pk).update(issued_on=issued_on)
        return invoice

    return make


def customer(invoice):
    invoice.refresh_from_db()
    return invoice.customer_name, invoice.customer_tax_id


def test_switched_off_changes_nothing(invoice):
    anna = invoice()
    assert retention.destroy_expired(today=datetime.date(2099, 1, 1)) == 0
    assert customer(anna) == ("Anna Prova", DNI)


def test_every_invoice_of_the_client_gets_the_same_reference_and_nothing_else_changes(
    invoice, switched_on
):
    first, second, company = invoice(), invoice("00000000-t"), invoice(CIF, "Escola Inventada SL")
    before = Invoice.objects.filter(pk=first.pk).values().get()
    assert retention.destroy_expired(today=datetime.date(2032, 12, 31)) == 0
    assert retention.destroy_expired(today=AFTER) == 1
    reference = f"CLI-{first.pk:04d}"
    assert customer(first) == customer(second) == (reference, reference)
    assert customer(company) == ("Escola Inventada SL", CIF)
    after = Invoice.objects.filter(pk=first.pk).values().get()
    assert after == {**before, "customer_name": reference, "customer_tax_id": reference}
    assert retention.destroy_expired(today=AFTER) == 0
    entries = AuditEntry.objects.filter(action=retention.DESTROYED)
    assert entries.count() == 2 and DNI not in str(list(entries.values()))


def test_the_last_invoice_of_the_client_counts(invoice, switched_on):
    old, _new = invoice(), invoice(issued_on=datetime.date(2027, 1, 2))
    assert retention.destroy_expired(today=AFTER) == 0
    assert customer(old) == ("Anna Prova", DNI)
    assert retention.destroy_expired(today=datetime.date(2034, 1, 1)) == 1


def test_a_failed_invoice_can_still_go_out_so_it_is_kept(enabled, treasurer, switched_on):  # noqa: F811
    failed = failed_invoice(treasurer)
    Invoice.objects.filter(pk=failed.pk).update(customer_tax_id=DNI, customer_name="Anna Prova")
    assert retention.destroy_expired(today=datetime.date(2099, 1, 1)) == 0
    services.abandon(failed, reason="Prova inventada", by=treasurer)
    assert retention.destroy_expired(today=datetime.date(2099, 1, 1)) == 1


def test_an_unknown_document_is_kept_and_counted(invoice, switched_on, treasurer):  # noqa: F811
    foreign = invoice("FR123", "Client Estranger")
    assert retention.destroy_expired(today=AFTER) == 0
    assert customer(foreign) == ("Client Estranger", "FR123")
    notice = Notice.objects.get(account=treasurer)
    assert f"(núm. intern {foreign.pk})" in notice.text and "FR123" not in notice.text
    told = AuditEntry.objects.get(action="locked_data.kept_notified", target_id=str(treasurer.pk))
    assert told.actor_origin == "invoicing.destroy_expired_identities"
    assert told.details == {"kind": "invoicing.invoice", "ids": [foreign.pk]}


def test_the_daily_task_runs_it(monkeypatch):
    called = []
    monkeypatch.setattr(retention, "destroy_expired", lambda: called.append("noms"))
    monkeypatch.setattr(retention, "destroy_pdfs", lambda: called.append("pdf"))
    tasks.destroy_expired_identities(0)
    assert called == ["noms", "pdf"]


def test_a_client_that_fails_does_not_stop_the_others(invoice, switched_on, caplog):
    wrong, right = invoice("X0000000T", "Pau Prova"), invoice()
    Invoice.objects.filter(pk=wrong.pk).update(issued_on=datetime.date(9999, 1, 1))
    assert retention.destroy_expired(today=AFTER) == 1
    assert customer(wrong) == ("Pau Prova", "X0000000T")
    assert customer(right)[0].startswith("CLI-")
    assert f"factura {wrong.pk}" in caplog.text
    assert "Pau Prova" not in caplog.text and "X0000000T" not in caplog.text


# --- El PDF de la factura (P-1211 A, decisió 131) ------------------------------------------------


def has_pdf(invoice):
    invoice.pdf_file.refresh_from_db()
    file = invoice.pdf_file
    return file.deleted_at is None and storages["private"].exists(file.storage_key)


def test_p1211_the_pdf_of_the_client_goes_and_the_invoice_stays(invoice, switched_on):
    anna, company = invoice(), invoice(CIF, "Escola Inventada SL")
    assert has_pdf(anna) and has_pdf(company)
    assert retention.destroy_pdfs(today=AFTER) == 0  # primer, la identitat
    retention.destroy_expired(today=AFTER)
    before = Invoice.objects.filter(pk=anna.pk).values().get()
    assert retention.destroy_pdfs(today=datetime.date(2032, 12, 31)) == 0
    assert retention.destroy_pdfs(today=AFTER) == 1
    assert not has_pdf(anna) and has_pdf(company)
    assert Invoice.objects.filter(pk=anna.pk).values().get() == before
    assert retention.destroy_pdfs(today=AFTER) == 0


def test_p1211_switched_off_or_failing_the_pdf_stays(
    invoice, switched_on, settings, monkeypatch, caplog
):
    wrong, right = invoice("X0000000T", "Pau Prova"), invoice()
    retention.destroy_expired(today=AFTER)
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = False
    assert retention.destroy_pdfs(today=AFTER) == 0 and has_pdf(right)
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = True
    real = files.destroy

    def broken(file, **kwargs):
        if file == wrong.pdf_file:
            raise OSError("Prova")
        real(file, **kwargs)

    monkeypatch.setattr(files, "destroy", broken)
    assert retention.destroy_pdfs(today=AFTER) == 1
    assert has_pdf(wrong) and not has_pdf(right)
    assert f"PDF de la factura {wrong.pk}" in caplog.text


def test_p1210_the_log_never_had_the_name_of_the_client(invoice, treasurer):  # noqa: F811
    invoice(name="Anna Prova")
    written = str(list(AuditEntry.objects.values("details", "old_value", "new_value", "reason")))
    assert "Anna Prova" not in written and DNI not in written
