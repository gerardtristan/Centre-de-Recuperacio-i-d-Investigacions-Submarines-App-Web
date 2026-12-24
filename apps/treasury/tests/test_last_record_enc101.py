"""El termini legal es compta des de l'últim registre econòmic de la persona, sigui del mòdul que
sigui (RN-90; ENC-101): també una anul·lació, una devolució o un contramoviment de fa poc sobre un
cobrament antic. Només dades inventades."""

from contextlib import contextmanager
from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from django.utils import timezone

from apps.core import audit, charges, locked_data, privacy
from apps.core.models import LockedIdentity, Payment, PaymentCancellation
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.invoicing.models import Invoice
from apps.payments import refunds
from apps.payments.models import PaymentAttempt, Receipt, ReceiptCancellation, ReviewClosure
from apps.treasury import services
from apps.treasury.models import Movement, Reconciliation, ReconciliationUndo
from apps.treasury.tests.test_expired_reasons_enc101 import WHY, new_member
from apps.treasury.tests.test_reconciliation import lines, treasurer  # noqa: F401 (fixture)
from apps.treasury.tests.test_record_income import paid, record, transit  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
OLD, LATER = 2021, 2024


@pytest.fixture
def in_year(monkeypatch):
    """`with in_year(2021):` — el rellotge a l'1 de març d'aquell any."""

    @contextmanager
    def _in_year(year):
        moment = datetime(year, 3, 1, 12, tzinfo=UTC)
        with monkeypatch.context() as patch:
            patch.setattr(timezone, "now", lambda: moment)
            yield

    return _in_year


@pytest.fixture
def old(in_year, treasurer, transit):  # noqa: F811
    """Un cobrament del 2021 amb tot el que en penja, i un càrrec pendent."""
    with in_year(OLD):
        payment = paid(new_member().person)
        Payment.objects.filter(pk=payment.pk).update(paid_at=timezone.now())
        record(payment)
        pending = charges.create_charge(
            payment.charge.person, kind="fee", amount_cents=100, concept="Quota inventada",
            origin="proves", by=audit.system("proves"),
        )  # fmt: skip
        attempt = PaymentAttempt.objects.create(
            charge=payment.charge, method="card", amount_cents=9000
        )
        by_charge, by_movement = (
            Reconciliation.objects.create(statement_line=line, confirmed_by=treasurer)
            for line in lines(treasurer, (9000, "TRANSF"), (9000, "TRANSF 2"))
        )
        by_charge.matched_charges.add(payment.charge)
        by_movement.matched_movements.add(Movement.objects.get(payment=payment))
        Receipt.objects.create(attempt=attempt, number="PROVA-1")
        Invoice.objects.create(
            series="F", charge=payment.charge, customer_person=payment.charge.person,
            base_cents=9000, tax_cents=0, total_cents=9000, issued_on=date(OLD, 3, 1),
        )  # fmt: skip
    payment.refresh_from_db()
    payment.pending = pending
    return payment


def undo(payment, by, **matched):
    done = Reconciliation.objects.get(**matched)
    ReconciliationUndo.objects.create(reconciliation=done, reason=WHY, undone_by=by)


LATER_RECORDS = {
    "càrrec anul·lat": lambda p, by: charges.cancel(p.pending, WHY, by=by),
    "import canviat": lambda p, by: charges.change_amount(p.pending, 200, by=by, reason=WHY),
    "pagament anul·lat": lambda p, by: PaymentCancellation.objects.create(
        payment=p, reason=WHY, cancelled_by=by
    ),
    "devolució": lambda p, by: refunds.refund(p, 4000, reason=WHY, key=uuid4(), by=by),
    "contramoviment": lambda p, by: services.reverse(
        Movement.objects.get(payment=p), reason=WHY, by=by, origin=services.RECONCILIATION
    ),
    "rebut anul·lat": lambda p, by: ReceiptCancellation.objects.create(
        receipt=Receipt.objects.get(), note=WHY
    ),
    "«a revisar» tancat": lambda p, by: ReviewClosure.objects.create(
        attempt=PaymentAttempt.objects.get(), outcome="failed", closed_by=by
    ),
    "conciliació desfeta": lambda p, by: undo(p, by, matched_charges=p.charge),
    "casament desfet": lambda p, by: undo(p, by, matched_movements__payment=p),
    "factura rectificada": lambda p, by: Invoice.objects.create(
        series="R", number="R-9001", status="issued", customer_person=p.charge.person,
        rectifies=Invoice.objects.get(), issued_on=timezone.localdate(),
        base_cents=100, tax_cents=0, total_cents=100,
    ),
}  # fmt: skip


@pytest.mark.parametrize("later", LATER_RECORDS)
def test_any_later_record_counts_for_the_term(old, in_year, treasurer, later):  # noqa: F811
    person = old.charge.person
    assert not locked_data.is_expired(person.pk, date(OLD + 6, 12, 31))
    assert locked_data.is_expired(person.pk, date(OLD + 7, 1, 1))  # com fins ara
    with in_year(LATER):
        LATER_RECORDS[later](old, treasurer)
    assert not locked_data.is_expired(person.pk, date(LATER + 6, 12, 31))
    assert locked_data.is_expired(person.pk, date(LATER + 7, 1, 1))


@pytest.mark.parametrize("later", ["càrrec anul·lat", "devolució"])
def test_the_identity_and_the_reasons_wait_for_it(
    old, in_year, treasurer, settings, later  # noqa: F811
):  # fmt: skip
    """La identitat bloquejada es destrueix sense cap interruptor: una quota del 2021 anul·lada
    el 2024 es conserva fins al 31/12/2030, no fins al 31/12/2027."""
    settings.EXPIRED_ECONOMIC_REASONS_DESTROY_ENABLED = True
    with in_year(LATER):
        LATER_RECORDS[later](old, treasurer)
    person = privacy.anonymise_person(old.charge.person, by=treasurer)
    reasons = privacy._economic_reasons(person)

    def written():
        return sum(rows.filter(**{field: WHY}).count() for rows, field in reasons if field)

    before = written()
    for day in (date(OLD + 7, 1, 1), date(LATER + 6, 12, 31)):
        assert locked_data.destroy_expired(day) == privacy.destroy_expired_reasons(day) == 0
    assert LockedIdentity.objects.filter(person=person).exists() and written() == before > 0
    after = date(LATER + 7, 1, 1)
    assert locked_data.destroy_expired(after) == privacy.destroy_expired_reasons(after) == 1
    assert not written()


def test_a_person_still_in_the_term_costs_one_look(old, django_assert_num_queries):
    """La tasca de cada dia mira totes les persones esborrades: amb una data que encara compta ja
    n'hi ha prou, i no es miren les altres taules."""
    with django_assert_num_queries(4):  # les tres de llegir l'ajust i la dels càrrecs
        assert not locked_data.is_expired(old.charge.person_id, date(OLD + 6, 12, 31))
