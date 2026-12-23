"""ENC-041 (T-M09-29; RN-M09-31, CA-M09-38; MAN-55; P-1074): les factures d'una persona esborrada,
passat el termini legal. El registre es queda amb imports, dates i la referència; el PDF, que porta
el nom i el document, només es destrueix amb l'interruptor encès. Només dades inventades."""

import datetime

import pytest
from django.core.files.storage import storages

from apps.activities.tests.helpers import a_member
from apps.core import files, locked_data, privacy, tasks
from apps.core.models import AuditEntry, LockedIdentity, Person, PrivateFile, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.invoicing.models import Invoice
from apps.invoicing.tests.test_privacy_enc021 import enabled, invoiced  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
DELETED = files.audit.Action.FILE_DELETED


@pytest.fixture
def switched_on(settings):
    settings.EXPIRED_INVOICE_PDFS_DESTROY_ENABLED = True


@pytest.fixture
def erased(make_admin):  # noqa: F811
    """La identitat bloquejada d'una persona esborrada i la seva factura."""
    person = a_member().person
    Person.objects.filter(pk=person.pk).update(
        last_name="Vençuda Inventada", id_document_type="dni", id_document_number="12345678Z"
    )
    person.refresh_from_db()
    invoice = invoiced(person)
    privacy.anonymise_person(person, by=make_admin(Role.Code.ADMINISTRATOR))
    return LockedIdentity.objects.get(person=person), invoice


@pytest.fixture
def run(monkeypatch, django_capture_on_commit_callbacks):
    """La tasca de cada dia, com si fos `day`."""

    def _run(day):
        with monkeypatch.context() as patch, django_capture_on_commit_callbacks(execute=True):
            real = locked_data.timezone.localdate
            patch.setattr(
                locked_data.timezone, "localdate", lambda *args: real(*args) if args else day
            )
            tasks.destroy_expired_locked_data(0)

    return _run


def is_stored(invoice) -> bool:
    pdf = PrivateFile.objects.get(pk=invoice.pdf_file_id)
    exists = storages["private"].exists(pdf.storage_key)
    assert exists is (pdf.deleted_at is None)
    return exists


def rectify(invoice, issued_on):
    return Invoice.objects.create(
        series="R", number="R-9001", issued_on=issued_on, status="issued", rectifies=invoice,
        customer_person=invoice.customer_person, charge=invoice.charge,
        base_cents=100, tax_cents=0, total_cents=100,
    )  # fmt: skip


def test_a_later_invoice_extends_the_legal_term(erased):
    """Una rectificativa emesa anys després també s'ha de conservar tot el termini."""
    locked, invoice = erased
    year = locked_data.last_record_date(locked).year
    rectify(invoice, datetime.date(year + 2, 3, 1))
    assert locked_data.expires_on(locked) == datetime.date(year + 8, 12, 31)
    assert locked_data.destroy_expired(today=datetime.date(year + 7, 1, 1)) == 0


def test_p_1074_switched_off_the_pdf_stays_as_now(erased, run):
    locked, invoice = erased
    run(locked_data.expires_on(locked) + datetime.timedelta(days=1))
    assert not LockedIdentity.objects.filter(pk=locked.pk).exists()
    assert is_stored(invoice)


def test_switched_on_the_pdf_goes_and_the_invoice_stays(erased, run, switched_on):
    locked, invoice = erased
    before = Invoice.objects.filter(pk=invoice.pk).values().get()
    limit = locked_data.expires_on(locked)

    run(limit)  # l'últim dia encara hi és
    assert is_stored(invoice)
    run(limit + datetime.timedelta(days=1))
    assert not is_stored(invoice)

    assert Invoice.objects.filter(pk=invoice.pk).values().get() == before
    person = Invoice.objects.get(pk=invoice.pk).customer_person
    assert (person.first_name, person.last_name, person.id_document_number) == (
        person.anonymous_ref, "", "",
    )  # fmt: skip
    entry = AuditEntry.objects.get(action=DELETED, target_id=str(invoice.pdf_file_id))
    assert (entry.actor_kind, entry.actor_origin) == ("system", locked_data.DESTROY_ORIGIN)
    assert entry.details == {"kind": PrivateFile.Kind.ISSUED_INVOICE}  # cap nom ni document
    run(limit + datetime.timedelta(days=2))  # tornar-ho a fer no fa res
    assert AuditEntry.objects.filter(action=DELETED).count() == 1


def test_a_file_that_fails_is_logged_and_the_task_goes_on(
    erased, run, switched_on, monkeypatch, caplog
):
    def broken(*args, **kwargs):
        raise OSError("Prova")

    locked, invoice = erased
    monkeypatch.setattr(files, "delete_now", broken)
    run(locked_data.expires_on(locked) + datetime.timedelta(days=1))
    assert is_stored(invoice) and f"fitxer bloquejat {invoice.pdf_file_id}" in caplog.text


def test_switching_it_on_later_also_reaches_who_had_already_expired(erased, run, settings):
    locked, invoice = erased
    after = locked_data.expires_on(locked) + datetime.timedelta(days=1)
    run(after)
    settings.EXPIRED_INVOICE_PDFS_DESTROY_ENABLED = True
    run(after)
    assert not is_stored(invoice)


def test_a_person_who_is_not_erased_never_loses_an_invoice(erased, run, switched_on):
    locked, _invoice = erased
    kept = invoiced(a_member().person)
    run(locked_data.expires_on(locked) + datetime.timedelta(days=1))
    assert is_stored(kept)


def test_without_a_locked_identity_the_term_still_counts(erased, run, switched_on):
    """La destrucció mira la data dels registres, no només que ja no hi hagi identitat."""
    locked, invoice = erased
    limit = locked_data.expires_on(locked)
    LockedIdentity.objects.filter(pk=locked.pk).delete()
    run(limit)
    assert is_stored(invoice)
