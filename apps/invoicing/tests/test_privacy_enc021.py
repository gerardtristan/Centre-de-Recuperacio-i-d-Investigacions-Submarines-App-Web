"""ENC-021: les factures a l'exportació i a l'esborrat RGPD (M09-8 `invoicing.block`; L-M09-07;
P-1045 B i P-1046 A, decisió 128; decisions 028 i 058, punt 7). Soci i no soci. Obrir el PDF amb
M13 i motiu: `test_locked_pdf_enc023.py`. Només dades inventades."""

import pytest

from apps.activities.tests.helpers import a_member
from apps.core import files
from apps.core import privacy as core_privacy
from apps.core.models import Department, LockedIdentity, PrivateFile, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.invoicing import services
from apps.invoicing.models import Invoice
from apps.invoicing.providers.fake import FakeInvoicingProvider
from apps.invoicing.tests.test_invoices import deliver_last, pay
from apps.treasury.tests.test_record_income import paid

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def enabled(monkeypatch):
    FakeInvoicingProvider.reset()
    monkeypatch.setattr(services, "enabled_kinds", lambda on=None: {"enrolment"})
    yield
    FakeInvoicingProvider.reset()


def invoiced(person=None):
    if person is None:
        charge = pay()  # una persona no sòcia
    else:
        general = Department.objects.get(name="General")
        charge = paid(person, kind="enrolment", amount=6000, department=general).charge
    deliver_last()
    return Invoice.objects.get(charge=charge)


def section(person):
    return core_privacy.export_person(person)["factures"]["factures"]


def test_the_export_has_own_invoices_and_nobody_elses():
    member = a_member().person
    own, other = invoiced(member), invoiced()
    (row,) = section(member)
    assert (row["numero"], row["estat"], row["total_centims"]) == (own.number, "Emesa", 6000)
    assert [r["numero"] for r in section(other.customer_person)] == [other.number]


def test_l_m09_07_member_invoice_and_pdf_are_kept_and_blocked(make_admin):  # noqa: F811
    treasurer = make_admin(Role.Code.TREASURER)
    member = a_member().person
    invoice = invoiced(member)
    assert files.can_access(treasurer, invoice.pdf_file)
    assert any("factura" in line for line in core_privacy.describe(member))

    person = core_privacy.anonymise_person(member, by=make_admin(Role.Code.ADMINISTRATOR))
    kept = Invoice.objects.get(pk=invoice.pk)
    assert (kept.number, kept.total_cents, kept.customer_person_id) == (
        invoice.number, 6000, person.pk,
    )  # fmt: skip
    pdf = PrivateFile.objects.get(pk=invoice.pdf_file_id)
    assert (pdf.expires_at, pdf.deleted_at) == (None, None)  # no s'esborra
    assert not files.can_access(treasurer, pdf)  # P-1045: bloquejat
    assert LockedIdentity.objects.filter(person=person).exists()


def test_p_1046_non_member_with_an_invoice_not_yet_issued_is_not_erased_yet():
    FakeInvoicingProvider.fail_next = 1
    invoice = invoiced()
    assert invoice.status == Invoice.Status.FAILED
    assert any("factura" in line for line in core_privacy.blockers(invoice.customer_person))
    services.retry_failed()
    assert core_privacy.blockers(invoice.customer_person) == []


def test_p_1086_a_failed_invoice_closed_by_the_treasurer_lets_the_erasure_go_on(
    monkeypatch,
    make_admin,  # noqa: F811
):
    """P-1086 A (decisió 130). Amb la facturació apagada ningú no la torna a demanar (RN-M09-19) i
    l'esborrat espera (P-1046 A) fins que el tresorer la tanca com a «no s'emetrà»."""
    FakeInvoicingProvider.fail_next = 1
    invoice = invoiced()
    person = invoice.customer_person
    monkeypatch.setattr(services, "enabled_kinds", lambda on=None: set())
    services.retry_failed()
    (line,) = core_privacy.blockers(person)
    assert f"núm. intern {invoice.pk}" in line and "Factures fallides" in line

    services.abandon(invoice, reason="Ja no facturem", by=make_admin(Role.Code.TREASURER))
    assert core_privacy.blockers(person) == []
    core_privacy.anonymise_person(person, by=make_admin(Role.Code.ADMINISTRATOR))
    kept = Invoice.objects.get(pk=invoice.pk)
    assert (kept.status, kept.total_cents) == (Invoice.Status.ABANDONED, 6000)
