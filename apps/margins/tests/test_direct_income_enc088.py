"""ENC-088: els ingressos directes d'una activitat (RN-M09-02, 03, 06, 07 i 08; RN-M02-15;
RN-M03-11; CA-M09-09, CA-M09-11 i CA-M09A-12). Les classes de reforç pagades, els patrocinis amb
activitat i el lloguer cobrat al participant compten al marge, una sola vegada, i un ajut mai.
Només dades inventades."""

from datetime import date

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.activities import reinforcement
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.conftest import instructors_in_warn_mode  # noqa: F401 (fixture)
from apps.activities.tests.helpers import an_outing
from apps.activities.tests.test_attendance import enrolled, opened
from apps.activities.tests.test_reinforcement import classes, course, propose  # noqa: F401
from apps.core import audit, charges
from apps.core.models import Department, Payment, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment.tests.test_assignments import keeper, manager  # noqa: F401 (fixtures)
from apps.equipment.tests.test_rental_charges import centre, rent, switch_on  # noqa: F401
from apps.expenses import income
from apps.expenses.models import OtherIncome
from apps.expenses.services import ExpenseRejected
from apps.expenses.tests.test_expenses import invoice
from apps.margins import calc, closing, reports
from apps.margins import services as margins
from apps.margins.tests.test_closing import paid_enrolment
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount

pytestmark = pytest.mark.django_db
SYSTEM = audit.system("proves-enc-088")
OCTOBER = (date(2026, 10, 1), date(2026, 10, 31))
NOVEMBER = (date(2026, 11, 1), date(2026, 11, 30))


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return make_admin(Role.Code.TREASURER)


@pytest.fixture
def done(manager):  # noqa: F811
    return opened(an_outing(manager), Activity.Status.DONE)


def pay(charge, fee=30):
    """El càrrec, cobrat amb targeta: l'ingrés i la comissió a la 04."""
    charges.record_payment(charge, method=Payment.Method.CARD, origin="provider", by=SYSTEM)
    payment = Payment.objects.get(charge=charge)
    treasury.record_income(payment, origin="provider", by=SYSTEM)
    treasury.record_fee(payment, fee, by=SYSTEM)
    return payment


def sponsor(by, activity=None, amount=20000, **extra):
    fields = {
        "kind": OtherIncome.Kind.SPONSORSHIP,
        "payer": "Nàutica Inventada SL",
        "amount_cents": amount,
        "account": TreasuryAccount.objects.get(name="Banc principal"),
        "value_date": date(2026, 10, 15),
        "department": Department.objects.get(name="General"),
        "by": by,
    }
    if activity is not None:
        fields["activity"] = activity
    return income.record_other_income(**{**fields, **extra})


def test_a_paid_reinforcement_counts_once_less_its_refund_and_its_fee(course):  # noqa: F811
    """RN-M02-15: el reforç és un càrrec «inscripció» amb origen `activities` (RN-M09-02)."""
    proposal = reinforcement.confirm(
        propose(course), by=course.manager, sessions_data=classes(course, 2)
    )
    price = course.student.charge.amount_cents
    pay(course.student.charge)
    before = margins.activity_margin(course.activity, calc.REAL)
    assert before.income_enrolments_cents == price  # el reforç, sense pagar, no hi és

    payment = pay(proposal.charge)
    margin = margins.activity_margin(course.activity, calc.REAL)
    assert margin.income_enrolments_cents == price + 3000
    assert (margin.other_direct_income_cents, margin.breakdown["commissions_cents"]) == (0, 60)
    assert margin.margin_cents == before.margin_cents + 3000 - 30

    treasury.record_refund(payment, 1000, reason="Una classe menys (inventat).", by=SYSTEM)
    after = margins.activity_margin(course.activity, calc.REAL)
    assert after.margin_cents == margin.margin_cents - 1000


def test_a_sponsorship_of_the_activity_is_other_direct_income(done, treasurer):
    paid_enrolment(done)
    record = sponsor(treasurer, done)
    sponsor(treasurer)  # sense activitat: només al departament
    margin = margins.activity_margin(done, calc.REAL)
    assert (margin.income_enrolments_cents, margin.other_direct_income_cents) == (6000, 20000)
    assert margin.margin_cents == 26000 - 30
    assert margin.margin_pct_tenths == 999  # sobre inscripcions i altres ingressos (RN-M09-13)

    # RN-T25: anul·lat, no compta.
    treasury.reverse(record.movement, reason="Es va registrar per error.", by=treasurer)
    margin = margins.activity_margin(done, calc.REAL)
    assert (margin.other_direct_income_cents, margin.margin_cents) == (0, 6000 - 30)


def test_a_paid_rental_charge_is_other_direct_income(done, keeper, centre, switch_on):  # noqa: F811
    """RN-M03-11, darrere del seu interruptor (apagat): aquí s'encén només per a la prova."""
    paid_enrolment(done)
    payment = pay(rent(done, centre, keeper).charge, fee=20)
    margin = margins.activity_margin(done, calc.REAL)
    assert (margin.income_enrolments_cents, margin.other_direct_income_cents) == (6000, 3000)
    assert margin.breakdown["commissions_cents"] == 50
    treasury.record_refund(payment, 3000, reason="No l'ha fet servir (inventat).", by=SYSTEM)
    margin = margins.activity_margin(done, calc.REAL)
    assert (margin.income_enrolments_cents, margin.other_direct_income_cents) == (6000, 0)


def test_rn_m09_06_the_forecast_has_the_real_direct_income_and_fees(course, treasurer):  # noqa: F811
    activity = course.activity
    price = course.student.charge.amount_cents
    assert margins.activity_margin(activity).income_enrolments_cents == price
    proposal = reinforcement.confirm(
        propose(course), by=course.manager, sessions_data=classes(course, 2)
    )
    sponsor(treasurer, activity, 5000)
    # Pendent o pagat, com una inscripció viva; el patrocini i les comissions, els reals.
    forecast = margins.activity_margin(activity)
    assert (forecast.income_enrolments_cents, forecast.other_direct_income_cents) == (
        price + 3000, 5000,
    )  # fmt: skip
    pay(proposal.charge)
    paid = margins.activity_margin(activity)
    assert paid.margin_cents == forecast.margin_cents - 30


def test_ca_m09_09_and_ca_m09a_12_a_grant_never_goes_to_an_activity(done, treasurer):
    resolution = invoice(treasurer.person)
    with pytest.raises(ExpenseRejected, match="activitat"):
        sponsor(treasurer, done, kind="grant", document_file=resolution)
    assert not OtherIncome.objects.exists()
    grant = sponsor(treasurer, kind="grant", document_file=resolution)
    with pytest.raises(IntegrityError), transaction.atomic():
        OtherIncome.objects.filter(pk=grant.pk).update(activity=done)
    assert margins.activity_margin(done, calc.REAL).other_direct_income_cents == 0


def test_ca_m09_11_a_sponsorship_after_the_closing_is_a_later_adjustment(done, treasurer):
    paid_enrolment(done)
    sponsor(treasurer, done, 1000)
    snapshot = closing.close_activity(done, by=treasurer)
    assert (snapshot.other_direct_income_cents, snapshot.margin_cents) == (1000, 6970)
    sponsor(treasurer, done, 20000)
    snapshot.refresh_from_db()
    assert closing.current(done).margin_cents == 6970
    assert closing.later_adjustments(snapshot).margin_effect_cents == 20000


def test_the_department_report_counts_each_income_once(done, treasurer):
    """El patrocini amb activitat ja és dins el seu marge; el que no en té, al departament."""
    general = Department.objects.get(name="General")
    Activity.objects.filter(pk=done.pk).update(department=general)
    done.refresh_from_db()
    sponsor(treasurer, done, 20000)
    sponsor(treasurer, None, 5000)
    assert reports.department_report(general, *OCTOBER).total_cents == 5000
    snapshot = closing.close_activity(done, by=treasurer)
    closed_on = timezone.localdate(snapshot.closed_at)  # de 0 a 1 h, l'UTC encara és ahir
    report = reports.department_report(general, date(2026, 10, 1), closed_on)
    assert (report.margins_total_cents, report.other_income_cents) == (20000, 5000)
    assert report.total_cents == 25000


@pytest.mark.parametrize("kind", ["sponsorship", "grant"])
def test_an_annulled_income_leaves_the_report_when_it_is_annulled(treasurer, kind):
    """RN-T25 i RN-T29: l'informe d'octubre no canvia; el contramoviment resta al novembre."""
    general = Department.objects.get(name="General")
    record = sponsor(treasurer, kind=kind, document_file=invoice(treasurer.person))
    treasury.reverse(
        record.movement, reason="Es va registrar per error.", by=treasurer,
        value_date=date(2026, 11, 3),
    )  # fmt: skip
    assert reports.department_report(general, *OCTOBER).total_cents == 20000
    assert reports.department_report(general, *NOVEMBER).total_cents == -20000


def test_the_enrolment_of_another_activity_does_not_count(done, manager, treasurer):  # noqa: F811
    other = opened(an_outing(manager, title="Una altra sortida"), Activity.Status.DONE)
    paid_enrolment(other)
    sponsor(treasurer, other)
    enrolled(done, "Sense càrrec")
    assert Enrolment.objects.filter(activity=done, charge__isnull=False).count() == 0
    margin = margins.activity_margin(done, calc.REAL)
    assert (margin.income_enrolments_cents, margin.other_direct_income_cents) == (0, 0)
