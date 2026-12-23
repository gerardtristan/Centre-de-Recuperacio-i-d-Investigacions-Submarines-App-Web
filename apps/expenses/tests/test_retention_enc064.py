"""ENC-064 (P-1210 A i P-1211 A, decisió 131; RN-M09-31): amb la identitat del proveïdor també se'n
van el nom i el NIF del registre d'activitat i els documents de les despeses. El registre continua
sent immutable per a tota la resta. Només dades i fitxers inventats."""

from datetime import date, datetime

import pytest
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, connection, transaction
from django.db.models import QuerySet
from django.urls import reverse
from django.utils import timezone

from apps.core import audit
from apps.core.models import AuditEntry, PrivateFile
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses import catalogues, documents, retention, services
from apps.expenses.models import Expense, Supplier
from apps.expenses.tests.test_expenses import data, treasurer  # noqa: F401 (fixture)
from apps.expenses.tests.test_retention_enc052 import switched_on  # noqa: F401 (fixture)
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
DNI, NIE, CIF = "00000000T", "X0000000T", "B00000000"
AFTER = date(2033, 1, 1)
INVOICE, PROOF = documents.Document.INVOICE, documents.Document.PAYMENT_PROOF


def pdf(text):
    return SimpleUploadedFile("document.pdf", f"%PDF-1.7\n%{text}\n".encode())


def close(expense, year=2026):
    """Anul·lada i sense tocar des d'aquell any."""
    touched = timezone.make_aware(datetime(year, 11, 1, 12))
    Expense.objects.filter(pk=expense.pk).update(status="annulled", updated_at=touched)


@pytest.fixture
def with_documents(treasurer):  # noqa: F811
    """`with_documents(nif, nom)`: una despesa del 2026 amb tota mena de documents: la factura
    il·legible i la nova, el comprovant i una còpia emmascarada pujada dues vegades."""

    def make(tax_id=DNI, name="Anna Prova Inventada"):
        supplier = catalogues.create(Supplier, by=treasurer, name=name, tax_id=tax_id)
        expense = services.record_expense(by=treasurer, **data(supplier))
        documents.attach(expense, INVOICE, pdf("borrosa"), by=treasurer)
        documents.mark_illegible(expense, INVOICE, reason="No es llegeix", by=treasurer)
        documents.attach(expense, INVOICE, pdf("factura"), by=treasurer)
        documents.attach(expense, PROOF, pdf("comprovant"), by=treasurer)
        for text in ("tapada", "tapada, segon intent"):
            documents.attach_masked_copy(expense, PROOF, pdf(text), by=treasurer)
        close(expense)
        return expense

    return make


def files_of(expense):
    return PrivateFile.objects.filter(download_name__contains=f"-despesa-{expense.pk}.")


def stored(expense):
    return [f for f in files_of(expense) if storages["private"].exists(f.storage_key)]


# --- El registre d'activitat (P-1210 A) ----------------------------------------------------------


def test_p1210_the_name_and_the_tax_id_leave_the_log_and_the_rest_stays(treasurer, switched_on):  # noqa: F811
    anna, other = (
        catalogues.create(Supplier, by=treasurer, name="Anna Porva", tax_id=tax_id)
        for tax_id in (DNI, NIE)
    )
    for supplier in (anna, other):
        catalogues.update(supplier, by=treasurer, name="Anna Prova", tax_id=supplier.tax_id)
    close(services.record_expense(by=treasurer, **data(anna)))
    before = list(AuditEntry.objects.order_by("pk").values())
    assert retention.destroy_expired(today=AFTER) == 1

    ref = anna.reference
    after = list(AuditEntry.objects.filter(pk__lte=before[-1]["id"]).order_by("pk").values())
    created, changed = (
        next(e for e in after if e["action"] == action and e["target_id"] == str(anna.pk))
        for action in ("expenses.supplier_created", "expenses.supplier_changed")
    )
    assert created["details"] == {"name": ref, "tax_id": ref}
    assert (changed["field"], changed["old_value"], changed["new_value"]) == ("name", ref, ref)
    for old, new in zip(before, after, strict=True):
        if new["id"] in (created["id"], changed["id"]):  # l'acció, la data i l'actor es queden
            old, new = (
                {k: v for k, v in e.items() if k not in ("old_value", "new_value", "details")}
                for e in (old, new)
            )
        assert old == new


def test_the_log_is_still_immutable_for_everything_else(treasurer):  # noqa: F811
    """Amb el paràmetre posat, només hi entra la referència de la fitxa, i només al nom i al NIF."""
    anna = catalogues.create(Supplier, by=treasurer, name="Anna Porva", tax_id=DNI)
    catalogues.update(anna, by=treasurer, name="Anna Prova", tax_id=DNI)
    other = catalogues.create(Supplier, by=treasurer, name="Pau Prova", tax_id=NIE)
    category = catalogues.create(catalogues.ExpenseCategory, by=treasurer, name="Inventada")
    ref = anna.reference

    def entry(target, action="created"):
        return AuditEntry.objects.get(target_id=str(target.pk), action__endswith=f"_{action}",
                                      target_type=target._meta.label_lower)  # fmt: skip

    def refused(row, setting=audit._THIRD_PARTY_SETTING, **values):
        with pytest.raises(DatabaseError, match="no es pot modificar"), transaction.atomic():
            with audit.identity_substitution(setting):
                QuerySet(AuditEntry).filter(pk=row.pk).update(**values)

    created, changed = entry(anna), entry(anna, "changed")
    substituted = {"name": ref, "tax_id": ref}
    refused(created, details=substituted)  # la fitxa encara porta el nom
    Supplier.objects.filter(pk=anna.pk).update(name=ref, tax_id=ref)
    for values in (
        {"details": {"name": "Un altre nom", "tax_id": ref}},
        {"details": {"name": other.reference, "tax_id": ref}},
        {"details": {**substituted, "nota": ref}},
        {"details": {"tax_id": ref}},
        {"details": substituted, "reason": ref},
        {"details": substituted, "action": "expenses.altra"},
        {"details": substituted, "created_at": timezone.now()},
        {"details": substituted, "actor_account": None},
        {"old_value": ref},  # no hi havia cap valor
    ):
        refused(created, **values)
    refused(changed, old_value="Un altre nom")
    refused(changed, new_value=None)
    refused(changed, field="tax_id")
    refused(entry(other), details=substituted)
    refused(entry(category), details={"name": ref})
    refused(created, setting=audit._SUBSTITUTION_SETTING, details=substituted)
    with pytest.raises(DatabaseError), transaction.atomic():
        QuerySet(AuditEntry).filter(pk=created.pk).update(details=substituted)  # sense paràmetre
    for sql in ("DELETE FROM core_auditentry", "TRUNCATE core_auditentry CASCADE"):
        with pytest.raises(DatabaseError), transaction.atomic():
            with audit.identity_substitution(audit._THIRD_PARTY_SETTING):
                with connection.cursor() as cursor:
                    cursor.execute(sql)
    assert audit.substitute_third_party(anna, ref) == 2


# --- Els documents (P-1211 A) --------------------------------------------------------------------


def test_p1211_every_document_of_the_expense_goes_and_the_expense_stays(
    with_documents,
    switched_on,  # noqa: F811
    django_capture_on_commit_callbacks,
):
    mine, company = with_documents(), with_documents(CIF, "Nàutica Inventada SL")
    assert (len(stored(mine)), len(stored(company))) == (5, 5)
    before = Expense.objects.filter(pk=mine.pk).values().get()
    assert retention.destroy_documents(today=AFTER) == 0  # primer, la identitat
    assert retention.destroy_expired(today=AFTER) == 1
    assert retention.destroy_documents(today=date(2032, 12, 31)) == 0
    with django_capture_on_commit_callbacks(execute=True):
        assert retention.destroy_documents(today=AFTER) == 5
    assert (len(stored(mine)), len(stored(company))) == (0, 5)
    assert not files_of(mine).filter(deleted_at__isnull=True).exists()
    assert Expense.objects.filter(pk=mine.pk).values().get() == before
    assert retention.destroy_documents(today=AFTER) == 0
    entries = AuditEntry.objects.filter(action=audit.Action.FILE_DELETED)
    assert entries.count() == 5 and {e.actor_origin for e in entries} == {
        "expenses.destroy_expired_identities"
    }


def test_switched_off_no_document_is_touched(with_documents, settings):
    expense = with_documents()
    Supplier.objects.update(name="PROV-0001", tax_id="PROV-0001")
    assert settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED is False
    assert retention.destroy_documents(today=date(2099, 1, 1)) == 0
    assert len(stored(expense)) == 5


def test_a_proof_shared_with_someone_else_waits_for_both(with_documents, switched_on, treasurer):  # noqa: F811
    anna, pau = with_documents(), with_documents(NIE, "Pau Prova")
    shared = anna.payment_proof_file or Expense.objects.get(pk=anna.pk).payment_proof_file
    Expense.objects.filter(pk=pau.pk).update(payment_proof_file=shared)
    close(pau, year=2028)
    assert retention.destroy_expired(today=AFTER) == 1
    assert retention.destroy_documents(today=AFTER) == 4
    assert stored(anna) == [shared]
    later = date(2035, 1, 1)
    assert retention.destroy_expired(today=later) == 1
    retention.destroy_documents(today=later)
    assert stored(anna) == []


def test_a_document_that_fails_is_tried_again_and_does_not_stop_the_others(
    with_documents,
    switched_on,  # noqa: F811
    monkeypatch,
    caplog,
):
    expense = with_documents()
    retention.destroy_expired(today=AFTER)
    wrong = files_of(expense).first()
    storage, real = storages["private"], storages["private"].delete

    def broken(name):
        if name == wrong.storage_key:
            raise OSError("Prova")
        real(name)

    monkeypatch.setattr(storage, "delete", broken)
    assert retention.destroy_documents(today=AFTER) == 4
    wrong.refresh_from_db()
    assert wrong.deleted_at is None and stored(expense) == [wrong]
    assert f"document {wrong.pk}" in caplog.text and "Anna" not in caplog.text
    monkeypatch.setattr(storage, "delete", real)
    assert retention.destroy_documents(today=AFTER) == 1


def test_the_screen_says_the_document_was_destroyed(with_documents, switched_on, treasurer):  # noqa: F811
    expense = with_documents()
    browser, url = client_for(treasurer), reverse("administration:expense_documents",
                                                  args=[expense.pk])  # fmt: skip
    assert "Obre el document" in browser.get(url).content.decode()
    Expense.objects.filter(pk=expense.pk).update(status="to_pay")  # ni així no s'ofereix pujar-lo
    supplier = expense.supplier
    Supplier.objects.filter(pk=supplier.pk).update(
        name=supplier.reference, tax_id=supplier.reference
    )
    files_of(expense).update(deleted_at=timezone.now())
    page = browser.get(url).content.decode()
    assert page.count("Document destruït") == 2
    assert "Obre el document" not in page and 'type="file"' not in page
    assert "Marca&#x27;l com a il·legible" not in page and "Marca'l com a il·legible" not in page
    assert supplier.reference in page and "250,00" in page and "15/10/2026" in page

    # Una pestanya oberta d'abans: el servidor també ho refusa.
    for action in ("attach", "masked", "illegible"):
        post = {"document": INVOICE, "action": action, "motiu": "Prova", "fitxer": pdf("nou")}
        answer = browser.post(url, post, follow=True).content.decode()
        assert "es van destruir en vèncer el termini" in answer
    assert files_of(expense).filter(deleted_at__isnull=True).count() == 0
