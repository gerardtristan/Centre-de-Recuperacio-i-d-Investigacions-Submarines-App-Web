"""ENC-093: la factura de cancel·lació arriba quan el període de la sortida ja és tancat. La llista
de control la demana igualment, fins que l'activitat es tanca amb la pèrdua o es porta amb un motiu
al període següent (L-M09-04; RN-M09-15, 26 i 32; CA-M09-29 i 39). També qualsevol cancel·lada amb
diners a la tresoreria: un patrocini o la comissió d'un cobrament tornat. Només dades inventades."""

import datetime

import pytest
from django.utils import timezone

from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import an_outing, general
from apps.activities.tests.test_attendance import opened
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses import allocation, services
from apps.expenses.models import Expense, ExpenseCategory, Supplier
from apps.expenses.tests.test_expenses import data, invoice
from apps.margins import calc, closing, period_closing, reports
from apps.margins import services as margins
from apps.margins.models import Period
from apps.margins.tests.test_closing import SYSTEM, paid_enrolment
from apps.margins.tests.test_direct_income_enc088 import sponsor
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("january_2027")]
JUNE = (datetime.date(2027, 6, 1), datetime.date(2027, 6, 30))
JULY = (datetime.date(2027, 7, 1), datetime.date(2027, 7, 31))
AUGUST = (datetime.date(2027, 8, 1), datetime.date(2027, 8, 31))
LABEL = "Activitat cancel·lada amb despeses o ingressos, sense tancar: Sortida amb vent."


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return make_admin(Role.Code.TREASURER)


@pytest.fixture
def late(make_admin, treasurer):  # noqa: F811
    """Una sortida del juny, cancel·lada; el juny es tanca net i la factura arriba al juliol."""
    june, july, august = (Period.objects.create(starts_on=a, ends_on=b) for a, b in
                          (JUNE, JULY, AUGUST))  # fmt: skip
    manager = make_admin(Role.Code.COURSES_MANAGER)
    activity = opened(an_outing(manager, title="Sortida amb vent"), Activity.Status.CANCELLED)
    assert activity.ends_on <= june.ends_on and period_closing.checklist(june) == []
    period_closing.close(june, by=treasurer)
    spent = services.record_expense(by=treasurer, **data(
        Supplier.objects.create(name="Centre Inventat SL"), amount_cents=3000,
        category=ExpenseCategory.objects.get(is_material_rental=True), department=general(),
        description="Cancel·lació d'una reserva", invoice_date=datetime.date(2027, 7, 5),
    ))  # fmt: skip
    Expense.objects.filter(pk=spent.pk).update(invoice_file=invoice(treasurer.person))
    spent.refresh_from_db()
    allocation.allocate(spent, [activity], "equal", by=treasurer)
    return type("Late", (), dict(activity=activity, spent=spent, july=july, august=august))


def _asked(period):
    return [i["label"] for i in period_closing.checklist(period) if i["key"].startswith("activity")]


def test_the_next_period_asks_for_it_and_the_loss_reaches_the_report(late, treasurer):
    bank = TreasuryAccount.objects.get(name="Banc principal")
    services.pay(late.spent, account=bank, value_date=datetime.date(2027, 7, 6), by=treasurer)
    # Mentre no es tanca, els 30 € no són a cap línia de l'informe: per això s'ha de demanar.
    assert reports.department_report(general(), *JULY).total_cents == 0
    assert _asked(late.july) == [LABEL]

    closed_at = timezone.make_aware(datetime.datetime(2027, 7, 20, 12))
    closing.close_activity(late.activity, by=treasurer, now=closed_at)
    assert _asked(late.july) == [] == _asked(late.august)
    assert reports.department_report(general(), *JULY).total_cents == -3000


def test_ca_m09_29_an_old_one_never_blocks_for_good(late, treasurer):
    key = f"activity:{late.activity.pk}"
    for period in (late.july, late.august):  # cada període, un motiu nou (RN-M09-26)
        assert _asked(period) == [LABEL]  # una vegada, encara que també vingui portada
        with pytest.raises(period_closing.PeriodNotReady):
            period_closing.close(period, by=treasurer)
        reason = f"Es mira amb el centre després del {period.ends_on} (inventat)."
        event = period_closing.close(period, by=treasurer, exceptions={key: reason})
        assert event.exceptions == [{"key": key, "label": LABEL, "reason": reason}]


def test_an_annulled_invoice_does_not_ask_for_anything(late, treasurer):
    services.annul(late.spent, reason="El centre l'ha retirada (inventat).", by=treasurer)
    assert _asked(late.july) == []


def test_an_outing_of_a_later_period_waits_for_its_own(late):
    start = datetime.date(2027, 8, 10)
    Activity.objects.filter(pk=late.activity.pk).update(starts_on=start, ends_on=start)
    assert (_asked(late.july), _asked(late.august)) == ([], [LABEL])


# --- Una cancel·lada amb altres diners ------------------------------------------------------------


@pytest.fixture
def cancelled(make_admin):  # noqa: F811
    """Una sortida del juny cancel·lada, encara sense diners, i el juny obert."""
    manager = make_admin(Role.Code.COURSES_MANAGER)
    activity = opened(an_outing(manager, title="Sortida amb vent"), Activity.Status.CANCELLED)
    return activity, Period.objects.create(starts_on=JUNE[0], ends_on=JUNE[1]), manager


def test_a_sponsorship_of_a_cancelled_outing_asks_to_close_it(cancelled, treasurer):
    activity, june, manager = cancelled
    sponsor(treasurer, activity, 20000)
    assert _asked(june) == [LABEL]
    snapshot = closing.close_activity(activity, by=treasurer)
    assert snapshot.margin_cents == 20000 and _asked(june) == []
    # Un d'anul·lat abans de tancar-la ja no és de ningú.
    other = opened(an_outing(manager, title="Una altra"), Activity.Status.CANCELLED)
    movement = sponsor(treasurer, other, 500).movement
    treasury.reverse(movement, reason="No es va cobrar (inventat).", by=treasurer)
    assert _asked(june) == []


def test_the_bank_fee_of_a_refunded_payment_asks_to_close_it(cancelled, treasurer):
    """RN-M02-13 i RN-T11: es torna tot i la comissió queda com a cost de l'activitat."""
    activity, june, _manager = cancelled
    payment = paid_enrolment(activity, amount=6000, fee=90)
    treasury.record_refund(payment, 6000, reason="Vent fort (inventat).", by=SYSTEM)
    Enrolment.objects.filter(activity=activity).update(
        status=Enrolment.Status.CANCELLED, cancelled_reason="Vent fort (inventat)."
    )
    assert margins.activity_margin(activity, calc.REAL).margin_cents == -90
    assert _asked(june) == [LABEL]


def test_the_list_does_not_ask_the_database_once_per_activity(cancelled, treasurer):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    activity, june, manager = cancelled
    sponsor(treasurer, activity, 100)
    with CaptureQueriesContext(connection) as one:
        period_closing.checklist(june)
    for number in range(3):
        extra = opened(an_outing(manager, title=f"Vent {number}"), Activity.Status.CANCELLED)
        sponsor(treasurer, extra, 100)
    with CaptureQueriesContext(connection) as four:
        assert len(period_closing.checklist(june)) == 4
    assert len(four) == len(one)
