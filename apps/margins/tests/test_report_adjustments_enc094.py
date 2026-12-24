"""ENC-094: «Ajustos posteriors» a l'informe per departament (RN-M09-04, 07, 16 i 24; L-M09-02;
CA-M09-11, 22 i 25). El que entra per a una activitat ja tancada surt al període on entra, una sola
vegada, i la suma dels informes de tots els períodes és el marge real d'ara. Només dades
inventades."""

import datetime

import pytest
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import reinforcement
from apps.activities.models import Activity
from apps.activities.tests.conftest import instructors_in_warn_mode  # noqa: F401 (fixture)
from apps.activities.tests.helpers import an_outing, general
from apps.activities.tests.test_attendance import enrolled, opened
from apps.activities.tests.test_reinforcement import classes, course, propose  # noqa: F401
from apps.core.demo_year import simulated_clock
from apps.core.models import Department, PrivateFile
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.dashboard import panels
from apps.equipment import assignments
from apps.equipment.tests.test_assignments import keeper, kind, manager  # noqa: F401 (fixtures)
from apps.equipment.tests.test_rental_charges import centre, rent, switch_on  # noqa: F401
from apps.expenses import allocation, services
from apps.expenses.models import Expense, ExpenseCategory, Supplier
from apps.expenses.tests.test_expenses import data, invoice
from apps.margins import calc, closing, period_closing, reports
from apps.margins import services as margins
from apps.margins.models import MarginSnapshot
from apps.margins.tests.test_closing import SYSTEM
from apps.margins.tests.test_direct_income_enc088 import sponsor
from apps.margins.tests.test_period_closing import DEC, NOV, admin, period, treasurer  # noqa: F401
from apps.margins.tests.test_recompute_enc089 import _frozen, paid_without_fee
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount
from apps.treasury.services import PeriodClosed

pytestmark = pytest.mark.django_db
OCT = (datetime.date(2026, 10, 1), datetime.date(2026, 10, 31))
JAN = (datetime.date(2027, 1, 1), datetime.date(2027, 1, 31))
PERIODS = (OCT, NOV, DEC, JAN)


def on(month, day, year=2026):
    """El rellotge d'aquell dia al migdia: també `recorded_at`, `created_at` i `closed_at`."""
    return simulated_clock(timezone.make_aware(datetime.datetime(year, month, day, 12)))


def spend(by, amount, day, activity=None, *, rental=False, pay=True):
    """Una despesa amb factura, pagada el mateix dia i, si cal, repartida sencera a l'activitat."""
    name = f"Proveïdor inventat {day} {amount}"
    category = {"category": ExpenseCategory.objects.get(is_material_rental=True)} if rental else {}
    spent = services.record_expense(
        by=by, **data(Supplier.objects.create(name=name), amount_cents=amount, invoice_date=day,
                      department=general(), **category),
    )  # fmt: skip
    document = PrivateFile.objects.filter(owner=by.person).first() or invoice(by.person)
    Expense.objects.filter(pk=spent.pk).update(invoice_file=document)
    if activity is not None:
        allocation.allocate(spent, None, "manual", by=by, amounts={activity: amount})
    if pay:
        bank = TreasuryAccount.objects.get(name="Banc principal")
        services.pay(Expense.objects.get(pk=spent.pk), account=bank, value_date=day, by=by)
    return Expense.objects.get(pk=spent.pk)


def report(days):
    return reports.department_report(general(), *days)


def total():
    return sum(report(days).total_cents for days in PERIODS)


def real(activity):
    return margins.activity_margin(activity, calc.REAL).margin_cents


@pytest.fixture
def done(manager):  # noqa: F811
    return opened(an_outing(manager, title="Sortida inventada"), Activity.Status.DONE)


def close(period_, by):
    """Tanca el període; el que la llista demana es porta al següent amb motiu."""
    items = period_closing.checklist(period_)
    reasons = {item["key"]: "Es mira el mes vinent (inventat)." for item in items}
    period_closing.close(period_, by=by, exceptions=reasons)


def test_the_reports_of_every_period_add_up_to_the_real_margin_of_now(done, treasurer, admin):  # noqa: F811
    november, december = period(NOV), period(DEC)
    with on(11, 14):
        first, second = paid_without_fee(done), paid_without_fee(done)  # cobrats el 13/11
        treasury.record_fee(first, 30, by=SYSTEM)
        boat = spend(treasurer, 2500, datetime.date(2026, 11, 14), done)
        early = sponsor(treasurer, done, 1000, value_date=datetime.date(2026, 11, 14))
    with on(11, 20):
        snapshot = closing.close_activity(done, by=treasurer)
    assert snapshot.margin_cents == 12000 + 1000 - 30 - 2500 == 10470
    assert (report(NOV).total_cents, report(DEC).total_cents) == (10470, 0)
    with on(12, 1):
        close(november, treasurer)

    with on(12, 5):
        fee = treasury.record_fee(second, 30, by=SYSTEM)  # CA-M09-25: comissió tardana del banc
        treasury.record_refund(first, 2000, reason="Devolució inventada.", by=SYSTEM)
        spend(treasurer, 700, datetime.date(2026, 12, 5), done)  # L-M09-02: factura tardana
        sponsor(treasurer, done, 500, value_date=datetime.date(2026, 12, 5))
    assert fee.original_value_date == datetime.date(2026, 11, 13)
    later = -30 - 2000 - 700 + 500
    assert report(DEC).later_adjustments_cents == later
    with on(12, 6):
        treasury.reverse(early.movement, reason="No es va cobrar (inventat).", by=treasurer)
        services.annul(boat, reason="Import malament (inventat).", by=treasurer)  # CA-M09-22
    later += -1000 + 2500
    assert report(DEC).later_adjustments_cents == later
    # El novembre, tancat, no ha canviat; i res no surt en cap altra línia.
    assert report(NOV).total_cents == 10470 and report(NOV).later_adjustments_cents == 0
    lines = report(DEC)
    assert (lines.margins_total_cents, lines.expenses_without_activity_cents) == (0, 0)
    assert (lines.other_income_cents, lines.grants_cents) == (0, 0)
    assert total() == 10470 + later == real(done)
    assert closing.later_adjustments(snapshot).margin_effect_cents == later

    # L'administració reobre el novembre per una despesa que faltava, i el marge es recalcula.
    with on(12, 10):
        period_closing.reopen(november, by=admin, reason="Faltava una despesa (inventat).")
        spend(treasurer, 300, datetime.date(2026, 11, 14), done)
        again = period_closing.recompute_margin(done, by=treasurer)
    assert report(NOV).margins_total_cents == again.margin_cents
    assert report(NOV).later_adjustments_cents == 0  # la despesa ja és al marge nou
    # L'embarcació i el patrocini de novembre hi continuen: es van anul·lar al desembre (RN-T29).
    assert again.margin_cents == 12000 + 1000 - 30 - 2500 - 700 - 300
    assert total() == real(done) == 12000 - 2000 + 500 - 60 - 700 - 300
    # Els tardans continuen al desembre (RN-M09-24); un cop recalculat, també el que arriba després.
    with on(12, 12):
        close(november, treasurer)
    with on(12, 20):
        treasury.record_refund(second, 100, reason="Una altra devolució inventada.", by=SYSTEM)
    assert report(DEC).later_adjustments_cents == -30 - 2000 + 500 - 1000 + 2500 - 100
    with on(1, 2, 2027):
        close(december, treasurer)
        spend(treasurer, 40, datetime.date(2027, 1, 2), done)
    assert report(JAN).later_adjustments_cents == -40
    assert total() == real(done)
    assert reports.department_report(general(), OCT[0], JAN[1]).total_cents == real(done)


@pytest.fixture
def reopened(done, treasurer, admin):  # noqa: F811
    """Tanca l'activitat i el novembre; `meanwhile`, amb ell tancat; l'administració el reobre."""

    def run(meanwhile=lambda: None):
        november = period(NOV)
        with on(11, 20):
            closing.close_activity(done, by=treasurer)
        with on(12, 1):
            close(november, treasurer)
        with on(12, 5):
            meanwhile()
        with on(12, 6):
            period_closing.reopen(november, by=admin, reason="Un error (inventat).")
        return november

    return run


@pytest.mark.parametrize(("rental", "pay"), [(False, True), (False, False), (True, True)])
def test_rn_t29_a_cost_annulled_before_the_recompute_is_subtracted_on_its_day(  # noqa: F811
    done, treasurer, reopened, rental, pay  # noqa: F811
):  # fmt: skip
    """El marge recalculat el manté; l'anul·lació surt al desembre, també si no estava pagada."""
    with on(11, 14):
        spent = spend(treasurer, 2500, datetime.date(2026, 11, 14), done, rental=rental, pay=pay)
    reopened(lambda: services.annul(spent, reason="Duplicada (inventat).", by=treasurer))
    assert (report(NOV).total_cents, report(DEC).total_cents) == (-2500, 2500)
    with on(12, 6):
        again = period_closing.recompute_margin(done, by=treasurer)
    assert again.margin_cents == -2500
    assert (report(NOV).total_cents, report(DEC).total_cents) == (-2500, 2500)
    assert total() == real(done) == 0


def test_rn_m09_16_a_corrected_allocation_counts_once_even_without_the_recompute(  # noqa: F811
    done, manager, treasurer, reopened  # noqa: F811
):  # fmt: skip
    """La factura passa a una altra activitat: surt del període de la primera, on era l'error, i
    entra a la segona el dia que s'hi reparteix. El novembre, on es va pagar, no en perd el cost."""
    right = opened(an_outing(manager, title="Una altra sortida"), Activity.Status.DONE)
    with on(11, 14):
        spent = spend(treasurer, 2500, datetime.date(2026, 11, 14), done)
    november = reopened()
    with on(12, 6):
        allocation.allocate(spent, [right], "equal", by=treasurer)
        closing.close_activity(right, by=treasurer)
    lines = report(NOV)
    assert (lines.margins_total_cents, lines.later_adjustments_cents) == (-2500, 2500)
    assert (report(DEC).total_cents, total()) == (0, real(done) + real(right))
    with on(12, 7):
        assert period_closing.recompute_margin(done, by=treasurer).margin_cents == 0
        close(november, treasurer)
    assert (report(NOV).total_cents, report(NOV).later_adjustments_cents) == (-2500, 0)
    assert total() == real(done) + real(right) == -2500


def test_a_corrected_amount_without_the_recompute_stays_in_its_period(  # noqa: F811
    done, treasurer, reopened  # noqa: F811
):  # fmt: skip
    """El repartiment era de 50 € i havia de ser de 30: la correcció és del novembre."""
    with on(11, 14):
        spent = spend(treasurer, 5000, datetime.date(2026, 11, 14), done)
    november = reopened()
    with on(12, 6):
        allocation.allocate(spent, None, "manual", by=treasurer, amounts={done: 3000})
        close(november, treasurer)
    lines = report(NOV)
    assert (lines.later_adjustments_cents, lines.expenses_without_activity_cents) == (2000, 2000)
    assert (lines.total_cents, report(DEC).total_cents) == (-5000, 0)


def test_rn_t29_a_closed_report_does_not_change_with_a_late_allocation(  # noqa: F811
    done, treasurer, reopened  # noqa: F811
):  # fmt: skip
    """La factura es paga al novembre i es reparteix al desembre: el novembre es queda igual."""
    with on(11, 14):
        spent = spend(treasurer, 5000, datetime.date(2026, 11, 14))

    def meanwhile():
        allocation.allocate(spent, [done], "equal", by=treasurer)
        assert report(NOV).total_cents == -5000
        december = report(DEC)
        assert december.expenses_without_activity_cents == december.later_adjustments_cents == -5000

    reopened(meanwhile)
    # Amb el marge recalculat, la part ja és al novembre: es resta allà, i no al desembre.
    with on(12, 6):
        assert period_closing.recompute_margin(done, by=treasurer).margin_cents == -5000
    lines = report(NOV)
    assert (lines.margins_total_cents, lines.expenses_without_activity_cents) == (-5000, 0)
    with on(12, 7):  # l'anul·lació torna la despesa sencera al desembre, repartida o no
        services.annul(spent, reason="Repetida (inventat).", by=treasurer)
    assert (report(NOV).total_cents, report(DEC).total_cents) == (-5000, 5000)


def test_what_enters_after_the_closing_but_in_the_same_period(done, treasurer):  # noqa: F811
    """Surt al costat del marge, al mateix informe; i mai abans que l'activitat es tanqui."""
    with on(11, 14):
        payment = paid_without_fee(done)
        cost = spend(treasurer, 900, datetime.date(2026, 11, 14))  # sense repartir
    with on(12, 3):
        closing.close_activity(done, by=treasurer)
    assert report(NOV).total_cents == -900
    with on(12, 4):
        treasury.record_fee(payment, 30, by=SYSTEM)  # data de valor del 13/11, encara obert
        allocation.allocate(cost, [done], "equal", by=treasurer)
    assert (report(NOV).total_cents, report(NOV).later_adjustments_cents) == (-900, 0)
    december = report(DEC)  # la factura, de «sense activitat» a la seva activitat
    assert (december.margins_total_cents, december.later_adjustments_cents) == (6000, -930)
    assert december.expenses_without_activity_cents == -900
    assert total() == real(done) == 5070


def test_an_open_activity_has_no_adjustments(done, treasurer):  # noqa: F811
    with on(12, 4):
        payment = paid_without_fee(done)
        treasury.record_refund(payment, 1000, reason="Devolució inventada.", by=SYSTEM)
        spend(treasurer, 700, datetime.date(2026, 12, 4), done)
    assert [report(days).total_cents for days in PERIODS] == [0, 0, 0, 0]


def test_the_late_reinforcement_and_rental_charge_are_adjustments(  # noqa: F811
    course, keeper, centre, switch_on, treasurer  # noqa: F811
):  # fmt: skip
    """Els dos altres càrrecs d'una activitat (RN-M09-02 i 03)."""
    from .test_direct_income_enc088 import pay

    activity = course.activity
    proposal = reinforcement.confirm(
        propose(course), by=course.manager, sessions_data=classes(course, 2)
    )
    rental = rent(activity, centre, keeper)
    with on(11, 20):
        MarginSnapshot.objects.create(**_frozen(activity, treasurer))
    with on(12, 5):
        pay(proposal.charge)
        pay(rental.charge)
    december = report(DEC)
    assert december.later_adjustments_cents == 3000 + 3000 - 60
    assert total() == real(activity)


def test_rn_m09_04_the_late_rental_invoice_replaces_the_estimate(  # noqa: F811
    done, treasurer, keeper, centre  # noqa: F811
):  # fmt: skip
    """Dues factures i l'anul·lació de totes dues: mai la factura i l'estimació alhora."""
    assignments.assign_rented(enrolled(done), kind("Jaquet"), centre, by=keeper)  # 25 €
    with on(11, 20):
        MarginSnapshot.objects.create(**_frozen(done, treasurer))
    with on(12, 5):
        first = spend(treasurer, 2600, datetime.date(2026, 12, 5), done, rental=True)
    assert report(DEC).later_adjustments_cents == -100
    with on(12, 6):
        second = spend(treasurer, 400, datetime.date(2026, 12, 6), done, rental=True, pay=False)
    assert report(DEC).later_adjustments_cents == -500
    with on(1, 5, 2027):
        services.annul(first, reason="Repetida (inventat).", by=treasurer)
        services.annul(second, reason="Repetida (inventat).", by=treasurer)  # sense pagar
    assert (report(DEC).total_cents, report(JAN).total_cents) == (-500, 500)
    assert total() == real(done) == -2500


def test_a_closed_margin_with_the_invoice_keeps_the_estimate_for_an_annulment(  # noqa: F811
    done, treasurer, keeper, centre  # noqa: F811
):  # fmt: skip
    assignments.assign_rented(enrolled(done), kind("Jaquet"), centre, by=keeper)
    with on(11, 14):
        spent = spend(treasurer, 2600, datetime.date(2026, 11, 14), done, rental=True)
    with on(11, 20):
        MarginSnapshot.objects.create(**_frozen(done, treasurer))
    with on(12, 5):
        services.annul(spent, reason="Repetida (inventat).", by=treasurer)
    assert (report(NOV).total_cents, report(DEC).later_adjustments_cents) == (-2600, 100)
    assert total() == real(done) == -2500


def test_a_late_invoice_shared_with_the_department_counts_each_part_once(done, treasurer):  # noqa: F811
    """La part de l'activitat, a l'ajust; la resta, a «despeses sense activitat» (S-M09-06)."""
    with on(11, 20):
        closing.close_activity(done, by=treasurer)
    with on(12, 5):
        spent = spend(treasurer, 1000, datetime.date(2026, 12, 5))
        allocation.allocate(spent, None, "manual", by=treasurer, amounts={done: 600})
    december = report(DEC)
    assert (december.later_adjustments_cents, december.expenses_without_activity_cents) == (
        -600, 400
    )  # fmt: skip
    assert december.total_cents == -1000
    with on(1, 5, 2027):
        services.annul(spent, reason="Repetida (inventat).", by=treasurer)
    assert (report(DEC).total_cents, report(JAN).total_cents) == (-1000, 1000)


def test_a_sponsorship_of_another_department_goes_with_the_activity(done, treasurer):  # noqa: F811
    """RN-M09-03: l'ingrés amb activitat és del seu marge, no del departament que el cobra."""
    other = Department.objects.create(name="Departament inventat")
    with on(11, 20):
        closing.close_activity(done, by=treasurer)
    with on(12, 5):
        sponsor(treasurer, done, 500, value_date=datetime.date(2026, 12, 5), department=other)
    assert (report(DEC).later_adjustments_cents, report(DEC).other_income_cents) == (500, 0)
    assert reports.department_report(other, *DEC).total_cents == 0
    grouped = reports.department_report(general(), *DEC, group_by="subtype")
    assert (grouped.margins_total_cents, grouped.total_cents) == (0, 500)


def test_ca_m09_22_an_annulled_expense_without_activity_counts_when_annulled(treasurer):  # noqa: F811
    """RN-M09-11 i RN-T29: com un ingrés anul·lat, el període on es va pagar no canvia."""
    november = period(NOV)
    with on(11, 14):
        spent = spend(treasurer, 900, datetime.date(2026, 11, 14))
    with on(12, 1):
        close(november, treasurer)
    with on(12, 5):
        services.annul(spent, reason="Factura equivocada (inventat).", by=treasurer)
    assert (report(NOV).expenses_without_activity_cents, report(NOV).total_cents) == (900, -900)
    assert (report(DEC).expenses_without_activity_cents, report(DEC).total_cents) == (-900, 900)


def test_the_number_of_queries_does_not_grow_with_the_activities(  # noqa: F811
    manager, treasurer, django_assert_num_queries  # noqa: F811
):  # fmt: skip
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    def one_more():
        activity = opened(an_outing(manager, title="Una altra"), Activity.Status.DONE)
        with on(11, 20):
            closing.close_activity(activity, by=treasurer)

    one_more()
    with CaptureQueriesContext(connection) as first:
        report(DEC)
    for _ in range(3):
        one_more()
    with django_assert_num_queries(len(first)):
        report(DEC)


# --- La pantalla, el CSV i el dashboard -----------------------------------------------------------


@pytest.fixture
def late_refund(done, treasurer):  # noqa: F811
    with on(11, 14):
        payment = paid_without_fee(done)
    with on(11, 20):
        closing.close_activity(done, by=treasurer)
    with on(12, 5):
        treasury.record_refund(payment, 2000, reason="Devolució inventada.", by=SYSTEM)


def test_the_screen_and_the_csv_have_the_line(login_as, late_refund, treasurer):  # noqa: F811
    query = {"departament": general().pk, "des_de": "2026-12-01", "fins_a": "2026-12-31",
             "agrupacio": "activity"}  # fmt: skip
    client = login_as(treasurer, AREA_ADMIN)
    html = main_of(client.get("/gestio/marges/informe/", query).content.decode())
    row = html.split("Ajustos posteriors</th>", 1)[1].split("</tr>", 1)[0]
    assert "-20,00" in row
    csv = client.get("/gestio/marges/informe/", {**query, "format": "csv"}).content.decode()
    assert "General;Ajustos posteriors;-2000" in csv
    assert csv.splitlines()[-1] == "General;Total del departament;-2000"


def test_the_dashboard_margin_is_still_the_frozen_one(late_refund):
    """El dashboard llegeix el mateix informe: «Marge de les activitats» no canvia de significat."""
    values = [panels.panel("economic", *days)["activity_margin"].value.value for days in (NOV, DEC)]
    assert values == [6000, 0]


def test_a_closed_period_still_refuses_a_backdated_annulment(done, treasurer):  # noqa: F811
    november = period(NOV)
    with on(11, 14):
        spent = spend(treasurer, 900, datetime.date(2026, 11, 14))
    with on(12, 1):
        close(november, treasurer)
        with pytest.raises(PeriodClosed):
            services.annul(spent, reason="Tard.", by=treasurer, value_date=NOV[1])
