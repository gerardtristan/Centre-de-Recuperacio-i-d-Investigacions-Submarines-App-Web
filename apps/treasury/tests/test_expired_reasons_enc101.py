"""ENC-101 (P-1234 C, decisió 132; RN-M01-51): els motius escrits a mà dels registres econòmics
d'una persona esborrada es queden fins que venç el termini legal; llavors passen a ser la
referència, també al registre d'activitat. Els imports, els estats i les dates no canvien. Apagat,
no es toca res. Només dades inventades."""

from datetime import date, timedelta
from uuid import uuid4

import pytest
from django.db import DatabaseError, connection, transaction
from django.db.models import QuerySet

from apps.core import audit, charges, locked_data, privacy, tasks
from apps.core.models import (
    AuditEntry,
    Charge,
    LockedIdentity,
    Payment,
    PaymentCancellation,
    Person,
)
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.invoicing.models import Invoice
from apps.members import fees
from apps.members.models import Member
from apps.members.tests.test_cards import add_fee, make_member
from apps.payments import refunds
from apps.payments.models import (
    PaymentAttempt,
    Receipt,
    ReceiptCancellation,
    RefundRequest,
)
from apps.treasury import services
from apps.treasury.models import Movement, Reconciliation, ReconciliationUndo
from apps.treasury.tests.test_reconciliation import lines, treasurer  # noqa: F401 (fixture)
from apps.treasury.tests.test_record_income import paid, record, transit  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
WHY = "L'Anna Prova Inventada ho ha demanat per un tema seu"


@pytest.fixture
def switched_on(settings):
    settings.EXPIRED_ECONOMIC_REASONS_DESTROY_ENABLED = True


def new_member():
    n = Member.objects.count()
    return make_member(number=9000 + n, document=f"0000000{n}T")


@pytest.fixture
def economic_life(treasurer, transit):  # noqa: F811
    """`economic_life()`: una persona amb una quota anul·lada i un pagament retornat en part, amb
    l'ingrés, el pagament i el rebut anul·lats, la conciliació desfeta i una factura. Tots els
    motius són `WHY`."""

    def make():
        member = new_member()
        person = member.person
        fees.cancel_fee(add_fee(member, period=2025), by=treasurer, reason=WHY)
        payment = paid(person, amount=12_000)
        record(payment)
        Payment.objects.filter(pk=payment.pk).update(reason=WHY)
        refunds.refund(payment, 4_000, reason=WHY, key=uuid4(), by=treasurer)
        income = Movement.objects.get(kind="income", payment=payment)
        services.reverse(income, reason=WHY, by=treasurer, origin=services.RECONCILIATION)
        PaymentCancellation.objects.create(payment=payment, reason=WHY, cancelled_by=treasurer)
        attempt = PaymentAttempt.objects.create(
            charge=payment.charge, method="card", amount_cents=12_000
        )
        receipt = Receipt.objects.create(attempt=attempt, number=f"PROVA-{payment.pk}")
        ReceiptCancellation.objects.create(receipt=receipt, note=WHY)
        reconciliation = Reconciliation.objects.create(
            statement_line=lines(treasurer, (12_000, "TRANSF"))[0], confirmed_by=treasurer
        )
        reconciliation.matched_charges.add(payment.charge)
        ReconciliationUndo.objects.create(
            reconciliation=reconciliation, reason=WHY, undone_by=treasurer
        )
        invoice = Invoice.objects.create(
            series="F", charge=payment.charge, customer_person=person,
            base_cents=12_000, tax_cents=0, total_cents=12_000,
        )  # fmt: skip
        for target in (payment, attempt, receipt, reconciliation, invoice):
            audit.record("proves.motiu", actor=treasurer, target=target, reason=WHY)
        return person

    return make


def erase(person, by):
    privacy.anonymise_person(person, by=by)
    person.refresh_from_db()
    return person


def term_end(person) -> date:
    return locked_data.expires_on(LockedIdentity.objects.get(person=person))


FIELDS = (
    (Charge, "cancel_reason"),
    (Payment, "reason"),
    (PaymentCancellation, "reason"),
    (RefundRequest, "reason"),
    (ReceiptCancellation, "note"),
    (Movement, "reason"),
    (ReconciliationUndo, "reason"),
)


def written():
    """Quants llocs guarden encara el motiu: {taula: files}, i el registre d'activitat."""
    found = {m._meta.label: m.objects.filter(**{f: WHY}).count() for m, f in FIELDS}
    return found | {"registre": AuditEntry.objects.filter(reason=WHY).count()}


def snapshot():
    """Totes les columnes, tret dels motius."""

    def without(rows, field):
        return [{k: v for k, v in row.items() if k != field} for row in rows]

    rows = [without(model.objects.order_by("pk").values(), field) for model, field in FIELDS]
    return rows, without(AuditEntry.objects.order_by("pk").values(), "reason")


def test_the_reasons_stay_until_the_term_and_then_only_they_change(
    economic_life, switched_on, treasurer  # noqa: F811
):  # fmt: skip
    person = erase(economic_life(), treasurer)
    before = written()
    assert all(before.values()) and before["registre"] >= 8  # es queden amb l'esborrat (028)
    last = term_end(person)
    assert locked_data.destroy_expired(today=last) == privacy.destroy_expired_reasons(last) == 0
    after = last + timedelta(days=1)
    # Amb la identitat encara bloquejada tampoc no es toquen: primer es destrueix ella.
    assert privacy.destroy_expired_reasons(after) == 0 and written() == before
    assert locked_data.destroy_expired(today=after) == 1

    kept = snapshot()
    assert privacy.destroy_expired_reasons(after) == 1
    assert not any(written().values())
    rows, log = snapshot()
    assert (rows, log[:-1]) == kept
    for model, field in FIELDS:
        assert set(model.objects.values_list(field, flat=True)) <= {"", person.anonymous_ref}
    entry = AuditEntry.objects.get(action=privacy.REASONS_DESTROYED)
    assert (entry.target_id, entry.details["reference"]) == (str(person.pk), person.anonymous_ref)
    assert entry.details["reasons"] >= sum(before.values()) and WHY not in str(log)
    assert privacy.destroy_expired_reasons(after) == 0  # idempotent, sense cap més entrada


def test_switched_off_changes_nothing(economic_life, treasurer, settings):  # noqa: F811
    assert settings.EXPIRED_ECONOMIC_REASONS_DESTROY_ENABLED is False  # el valor de sempre
    person = erase(economic_life(), treasurer)
    before, after = written(), term_end(person) + timedelta(days=1)
    assert locked_data.destroy_expired(today=after) == 1
    assert privacy.destroy_expired_reasons(after) == 0 and written() == before


def test_the_reasons_of_anyone_else_are_not_touched(economic_life, switched_on, treasurer):  # noqa: F811
    person, other = economic_life(), economic_life()
    before = written()
    after = term_end(erase(person, treasurer)) + timedelta(days=1)
    locked_data.destroy_expired(today=after)
    assert privacy.destroy_expired_reasons(after) == 1
    assert written() == {name: count // 2 for name, count in before.items()}
    kept = Charge.objects.get(person=other, status="cancelled", cancel_reason=WHY)
    entry = AuditEntry.objects.get(action=fees.CANCELLED_FEE, target_id=str(kept.annual_fee.pk))
    assert entry.reason == WHY


def test_a_reconciliation_with_someone_else_waits(economic_life, switched_on, treasurer):  # noqa: F811
    person = economic_life()
    other = paid(new_member().person)
    undo = ReconciliationUndo.objects.get()
    undo.reconciliation.matched_charges.add(other.charge)
    after = term_end(erase(person, treasurer)) + timedelta(days=1)
    locked_data.destroy_expired(today=after)
    privacy.destroy_expired_reasons(after)
    left = {name for name, count in written().items() if count}
    assert left == {"treasury.ReconciliationUndo", "registre"}
    with pytest.raises(DatabaseError), transaction.atomic(), audit.identity_substitution():
        QuerySet(ReconciliationUndo).filter(pk=undo.pk).update(reason=person.anonymous_ref)
    # Quan a l'altra persona també li venç, se'n van.
    erase(other.charge.person, treasurer)
    locked_data.destroy_expired(today=after)
    assert privacy.destroy_expired_reasons(after) >= 1 and not any(written().values())


def test_one_person_that_fails_does_not_stop_the_others(
    economic_life, switched_on, treasurer, monkeypatch  # noqa: F811
):  # fmt: skip
    people = [erase(economic_life(), treasurer) for _n in range(2)]
    after = max(map(term_end, people)) + timedelta(days=1)
    locked_data.destroy_expired(today=after)
    real = audit.substitute_reasons

    def fails(person, objects):
        done = real(person, objects)
        if person == people[0]:
            raise RuntimeError
        return done

    monkeypatch.setattr(audit, "substitute_reasons", fails)
    before = written()
    assert privacy.destroy_expired_reasons(after) == 1
    assert written() == {name: count // 2 for name, count in before.items()}


@pytest.mark.parametrize("model", [PaymentCancellation, Movement, ReconciliationUndo,
                                   ReceiptCancellation])  # fmt: skip
def test_the_database_only_accepts_the_reference_after_the_term(
    economic_life, treasurer, model  # noqa: F811
):  # fmt: skip
    field = "note" if model is ReceiptCancellation else "reason"
    person = erase(economic_life(), treasurer)
    ref, after = person.anonymous_ref, term_end(person) + timedelta(days=1)
    row = model.objects.filter(**{field: WHY}).first()
    table, rows = model._meta.db_table, QuerySet(model).filter(pk=row.pk)

    def refused(change, on=True):
        with pytest.raises(DatabaseError), transaction.atomic():
            if not on:
                change()
            else:
                with audit.identity_substitution():
                    change()

    refused(lambda: rows.update(**{field: ref}))  # la identitat encara és bloquejada
    locked_data.destroy_expired(today=after)
    refused(lambda: rows.update(**{field: ref}), on=False)
    refused(lambda: rows.update(**{field: "Un altre text"}))
    refused(lambda: rows.update(**{field: ref, "id": row.pk + 1000}))
    with connection.cursor() as cursor:
        refused(lambda: cursor.execute(f"DELETE FROM {table}"))  # noqa: S608 (taula nostra)
        refused(lambda: cursor.execute(f"TRUNCATE {table} CASCADE"))
        with audit.identity_substitution():
            assert rows.update(**{field: ref}) == 1


@pytest.mark.parametrize("model", [PaymentCancellation, Movement, ReconciliationUndo,
                                   ReceiptCancellation])  # fmt: skip
def test_the_database_only_accepts_the_reference_of_who_is_in_the_row(
    economic_life, treasurer, model  # noqa: F811
):  # fmt: skip
    """Ni la d'algú altre amb el termini vençut, ni la de qui s'ha esborrat sense cap càrrec: com
    que no té mai identitat bloquejada, valdria des del primer dia."""
    field = "note" if model is ReceiptCancellation else "reason"
    gone = economic_life()
    economic_life()  # l'última fila de cada taula és d'aquesta persona, que no s'esborra
    nothing = Person.objects.create(first_name="Sense", last_name="Càrrecs", origin="web")
    after = term_end(erase(gone, treasurer)) + timedelta(days=1)
    locked_data.destroy_expired(today=after)
    row = QuerySet(model).filter(pk=model.objects.filter(**{field: WHY}).latest("pk").pk)
    for person in (gone, erase(nothing, treasurer)):
        with pytest.raises(DatabaseError), transaction.atomic(), audit.identity_substitution():
            row.update(**{field: person.anonymous_ref})


def test_the_daily_task_runs_it_after_the_identity(monkeypatch):
    called = []
    for module, name in ((locked_data, "destroy_expired"), (locked_data, "destroy_expired_files"),
                         (privacy, "destroy_expired_reasons")):  # fmt: skip
        monkeypatch.setattr(module, name, lambda name=name: called.append(name))
    tasks.destroy_expired_locked_data(0)
    assert called == ["destroy_expired", "destroy_expired_files", "destroy_expired_reasons"]


def test_the_fixed_labels_of_a_cancelled_charge_survive(economic_life, switched_on, treasurer):  # noqa: F811
    """L'exempció continua sent una exempció: la categoria no és cap motiu."""
    person = economic_life()
    charge = charges.create_charge(
        person, kind="fee", amount_cents=100, concept="Quota inventada", origin="proves",
        by=audit.system("proves"),
    )  # fmt: skip
    charges.cancel(charge, WHY, by=treasurer, category=Charge.CancelCategory.EXEMPTION)
    after = term_end(erase(person, treasurer)) + timedelta(days=1)
    locked_data.destroy_expired(today=after)
    privacy.destroy_expired_reasons(after)
    charge.refresh_from_db()
    assert (charge.status, charge.cancel_category) == ("cancelled", "exemption")
    assert charge.cancel_reason == person.anonymous_ref
