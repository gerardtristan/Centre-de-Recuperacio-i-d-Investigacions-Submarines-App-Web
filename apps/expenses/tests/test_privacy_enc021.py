"""ENC-021: les despeses a l'exportació i a l'esborrat RGPD (M09-12; decisions 028 i 058, punt 7):
la persona avisada d'un document il·legible. Només dades inventades."""

import pytest

from apps.core import privacy as core_privacy
from apps.core.models import PrivateFile, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses import documents
from apps.expenses.models import DocumentIllegibleMark, Expense
from apps.expenses.tests.test_documents import (  # noqa: F401 (fixtures)
    INVOICE,
    expense,
    treasurer,
    uploader,
    with_invoice,
)

pytestmark = pytest.mark.django_db
REASON = "Foto borrosa (inventat)"


def test_the_export_has_the_illegible_marks_and_the_reason_goes_to_the_notes(
    with_invoice,  # noqa: F811
    treasurer,  # noqa: F811
    uploader,  # noqa: F811
):
    documents.mark_illegible(with_invoice, INVOICE, reason=REASON, by=treasurer)
    (row,) = core_privacy.export_person(uploader.person)["despeses"]["documents_illegibles"]
    assert (row["document"], row["substituit_el"]) == ("Factura", None)
    assert REASON not in str(row)
    assert REASON in {n["text"] for n in core_privacy.admin_notes(uploader.person)}
    assert core_privacy.export_person(treasurer.person)["despeses"]["documents_illegibles"] == []


def test_erasure_keeps_the_expense_its_documents_and_the_mark(
    with_invoice,  # noqa: F811
    treasurer,  # noqa: F811
    uploader,  # noqa: F811
    make_admin,  # noqa: F811
):
    mark = documents.mark_illegible(with_invoice, INVOICE, reason=REASON, by=treasurer)
    person = core_privacy.anonymise_person(uploader.person, by=make_admin(Role.Code.ADMINISTRATOR))
    expense = Expense.objects.get(pk=with_invoice.pk)  # noqa: F811
    assert (expense.amount_cents, expense.status) == (with_invoice.amount_cents, "to_pay")
    mark = DocumentIllegibleMark.objects.get(pk=mark.pk)
    assert (mark.notified_person_id, mark.reason) == (person.pk, REASON)
    kept = PrivateFile.objects.filter(owner=person, kind=PrivateFile.Kind.EXPENSE_INVOICE)
    assert kept.filter(expires_at__isnull=True, deleted_at__isnull=True).count() == 1
