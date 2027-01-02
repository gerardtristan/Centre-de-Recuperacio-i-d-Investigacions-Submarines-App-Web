"""ENC-084 (T-M09-31; L-M09-04, RN-M09-32, CA-M09-39): una activitat cancel·lada amb despeses rep la
factura de cancel·lació del centre i es tanca econòmicament amb la pèrdua, sense deixar de ser
cancel·lada ni tornar a avisar ningú. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import cancellation, extensions
from apps.activities.models import Activity
from apps.activities.states import InvalidTransition
from apps.activities.tests.helpers import START, an_open_outing, an_outing, general
from apps.activities.tests.test_attendance import opened
from apps.activities.tests.test_cancellation import NOW, enrol, pay, provider  # noqa: F401
from apps.activities.tests.test_enrolment import _committed_manager
from apps.core.models import AccountRole, AuditEntry, Charge, OutgoingEmail, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, rentals
from apps.equipment.models import DiveCentre
from apps.equipment.tests.test_assignments import keeper, kind  # noqa: F401 (fixture)
from apps.equipment.tests.test_rentals import centre  # noqa: F401 (fixture)
from apps.expenses import allocation, services
from apps.expenses.models import Expense, ExpenseAllocation, ExpenseCategory, Supplier
from apps.expenses.tests.test_allocation import expense
from apps.expenses.tests.test_expenses import data, invoice
from apps.margins import calc, closing, period_closing, planned, reports
from apps.margins import services as margins
from apps.margins.models import MarginSnapshot, Period
from apps.treasury.models import TreasuryAccount
from conftest import CommittedDataTestCase, run_together

A = Activity.Status
R = Role.Code
JUNE = (datetime.date(2027, 6, 1), datetime.date(2027, 6, 30))
WIND = "Vent fort (inventat)."


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return make_admin(R.TREASURER)


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


def centre_invoice(treasurer, amount=3000):
    """La factura de cancel·lació d'un centre: categoria «Lloguer», del mateix departament."""
    spent = services.record_expense(by=treasurer, **data(
        Supplier.objects.create(name="Centre Inventat SL"), invoice_date=START,
        amount_cents=amount, category=ExpenseCategory.objects.get(is_material_rental=True),
        description="Cancel·lació d'una reserva", department=general(),
    ))  # fmt: skip
    Expense.objects.filter(pk=spent.pk).update(invoice_file=invoice(treasurer.person))
    spent.refresh_from_db()
    return spent


@pytest.mark.django_db
def test_ca_m09_39_the_centre_bills_a_cancelled_outing(manager, treasurer, keeper, centre):  # noqa: F811
    activity = an_open_outing(manager)
    row, account = enrol(activity)
    pay(row, account)
    assignments.assign_rented(row, kind("Jaquet"), centre, by=keeper)
    rentals.mark_sent(rentals.generate(activity, centre, by=keeper).rental_list, by=keeper)
    (proposal,) = cancellation.cancel_activity(activity, by=manager, reason=WIND, now=NOW)

    spent = centre_invoice(treasurer)
    allocation.allocate(spent, [activity], "equal", by=treasurer)
    services.pay(spent, account=TreasuryAccount.objects.get(name="Banc principal"),
                 value_date=START, by=treasurer)  # fmt: skip
    # Mentre hi ha una devolució per decidir, no es tanca.
    with pytest.raises(closing.ClosingBlocked, match="1 proposta de devolució sense fer"):
        closing.close_activity(activity, by=treasurer)
    cancellation.decide_refund(proposal, approve=True, note="Vent.", by=treasurer)

    margin = margins.activity_margin(activity, calc.REAL)
    assert margin.breakdown["rental"]["source"] == "invoiced"
    assert margin.breakdown["rental"]["deviation_cents"] == 3000  # res de l'estimació del 03
    fees = margin.breakdown["commissions_cents"]
    assert (margin.income_enrolments_cents, margin.margin_cents) == (0, -3000 - fees)

    done = []
    extensions.activity_done.connect(lambda **kwargs: done.append(1), weak=False, dispatch_uid="p")
    charges, emails = Charge.objects.count(), OutgoingEmail.objects.count()
    try:
        snapshot = closing.close_activity(activity, by=treasurer)
    finally:
        extensions.activity_done.disconnect(dispatch_uid="p")
    activity.refresh_from_db()
    assert snapshot.margin_cents == margin.margin_cents
    assert (activity.status, activity.cancellation_reason) == (A.CANCELLED, WIND)
    assert activity.done_at is None and done == []
    assert (Charge.objects.count(), OutgoingEmail.objects.count()) == (charges, emails)
    assert AuditEntry.objects.filter(action=closing.ACTIVITY_CLOSED).count() == 1

    # La pèrdua surt a l'informe del departament; abans la despesa hi desapareixia.
    today = timezone.localdate()
    report = reports.department_report(general(), min(today, START), max(today, START))
    assert report.margins_total_cents == margin.margin_cents
    assert report.expenses_without_activity_cents == 0


@pytest.mark.django_db
def test_a_closed_cancelled_activity_is_frozen(manager, treasurer):
    activity = opened(an_outing(manager), A.CANCELLED)
    spent = centre_invoice(treasurer)
    allocation.allocate(spent, [activity], "equal", by=treasurer)
    closing.close_activity(activity, by=treasurer)
    with pytest.raises(InvalidTransition):
        closing.close_activity(activity, by=treasurer)
    with pytest.raises(services.ExpenseRejected, match="activitat tancada"):
        allocation.allocate(spent, None, "manual", by=treasurer, amounts={activity: 100})
    boat = ExpenseCategory.objects.get(name="Embarcació")
    with pytest.raises(services.ExpenseRejected, match="ja és tancada"):
        planned.set_planned_cost(activity, boat, 100, by=treasurer)
    assert MarginSnapshot.objects.get().margin_cents == -3000


@pytest.mark.django_db
def test_the_treasurer_allocates_and_closes_from_the_screens(login_as, manager, treasurer):
    activity = opened(an_outing(manager, title="Sortida amb vent"), A.CANCELLED)
    draft = an_outing(manager, title="Esborrany inventat")
    spent = centre_invoice(treasurer)
    client = login_as(treasurer, AREA_ADMIN)
    allocate = reverse("administration:expense_allocate", args=[spent.pk])
    html = main_of(client.get(allocate).content.decode())
    assert f"Sortida amb vent ({START:%d/%m/%Y}, cancel·lada)" in html and draft.title not in html
    client.post(allocate, {"criteri": "equal", "activitats": [activity.pk],
                           f"import-{activity.pk}": "30,00"})  # fmt: skip
    assert ExpenseAllocation.objects.get().amount_cents == 3000

    page = reverse("administration:activity_margin", args=[activity.pk])
    html = main_of(client.get(page).content.decode())
    assert "Marge real (en tancar-la)" in html and "Pèrdua" in html
    assert "continua cancel·lada" in html
    close = reverse("administration:activity_margin_close", args=[activity.pk])
    html = main_of(client.post(close, follow=True).content.decode())
    assert "Marge congelat" in html and "Pèrdua" in html
    assert "Desa el cost previst" not in html and close not in html
    # Tancada: aquesta factura ja no es reparteix, i una de tardana la troba a part (ENC-096).
    html = main_of(client.get(allocate).content.decode())
    assert "no es torna a repartir" in html and "<form" not in html
    late = reverse("administration:expense_allocate", args=[expense(treasurer, 1000).pk])
    form = main_of(client.get(late).content.decode()).split("<form", 1)[1]
    assert form.index("activitat ja tancada") < form.index("Sortida amb vent")
    assert "cancel·lada, tancada)" in form and 'name="activitats"' not in form


@pytest.mark.django_db
def test_the_period_checklist_asks_to_close_a_cancelled_activity_with_costs(manager, treasurer):
    june = Period.objects.create(starts_on=JUNE[0], ends_on=JUNE[1])
    activity = opened(an_outing(manager, title="Sortida amb vent"), A.CANCELLED)
    opened(an_outing(manager), A.CANCELLED)  # sense cap despesa: no hi ha res per tancar
    assert period_closing.checklist(june) == []
    allocation.allocate(centre_invoice(treasurer), [activity], "equal", by=treasurer)
    assert period_closing.checklist(june) == [{
        "key": f"activity:{activity.pk}",
        "label": "Activitat cancel·lada amb despeses o ingressos, sense tancar: Sortida amb vent.",
    }]  # fmt: skip
    closing.close_activity(activity, by=treasurer)
    assert period_closing.checklist(june) == []


@pytest.mark.django_db
def test_an_unsent_rental_list_does_not_block_a_cancelled_activity(manager, treasurer, keeper):  # noqa: F811
    # L-M03-05: en una cancel·lada només compten les llistes ja enviades (avisar el centre).
    activity = an_open_outing(manager)
    rentals.generate(activity, DiveCentre.objects.create(name="Centre B"), by=keeper)
    assert closing.blockers(activity) == ["Hi ha 1 llista de lloguer sense enviar."]
    cancellation.cancel_activity(activity, by=manager, reason=WIND, now=NOW)
    activity.refresh_from_db()
    assert closing.blockers(activity) == []


class TestTwoClosingsAtOnce(CommittedDataTestCase):
    def test_a_cancelled_activity_has_a_single_frozen_margin(self):
        treasurer = _committed_manager()
        AccountRole.objects.create(admin_account=treasurer, role=Role.objects.get(code=R.TREASURER))
        activity = opened(an_outing(treasurer), A.CANCELLED)

        def close():
            try:
                closing.close_activity(Activity.objects.get(pk=activity.pk), by=treasurer)
            except InvalidTransition:
                return "rebutjada"
            return "tancada"

        assert sorted(run_together([close, close])) == ["rebutjada", "tancada"]
        assert MarginSnapshot.objects.filter(activity=activity).count() == 1
