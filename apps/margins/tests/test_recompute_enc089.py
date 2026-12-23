"""ENC-089: recalcular el marge d'un període reobert, amb els moviments tardans a part, i l'ajust
posterior amb les anul·lacions (RN-M09-04, 07, 11, 16 i 24; RN-T29 i RN-T31; CA-M09-11, 22, 25 i 26;
MG6 i MG7). Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity
from apps.activities.tests.helpers import an_outing
from apps.activities.tests.test_attendance import enrolled, opened
from apps.activities.tests.test_enrolment import _committed_manager
from apps.core.models import AccountRole, AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments
from apps.equipment.tests.test_assignments import keeper, kind, manager  # noqa: F401 (fixtures)
from apps.equipment.tests.test_rental_charges import centre  # noqa: F401 (fixture)
from apps.expenses import allocation, services
from apps.expenses.models import Expense, ExpenseCategory
from apps.margins import calc, closing, period_closing
from apps.margins import services as margins
from apps.margins.models import MarginSnapshot
from apps.margins.tests.test_closing import SYSTEM, boat_invoice
from apps.margins.tests.test_direct_income_enc088 import sponsor
from apps.margins.tests.test_period_closing import NOV, admin, period, treasurer  # noqa: F401
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount
from apps.treasury.tests.test_record_income import paid
from conftest import CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db
A = Activity.Status
DEC_1 = datetime.date(2026, 12, 1)


def at(month, day):
    return timezone.make_aware(datetime.datetime(2026, month, day, 12))


def paid_without_fee(activity, amount=6000):
    """Una inscripció cobrada el 13/11/2026; el banc encara no ha dit la comissió."""
    row = enrolled(activity, "Pagada")
    payment = paid(row.person, kind="enrolment", amount=amount, department=activity.department)
    row.charge = payment.charge
    row.save(update_fields=["charge"])
    treasury.record_income(payment, origin="provider", by=SYSTEM)
    return payment


@pytest.fixture
def done(manager):  # noqa: F811
    return opened(an_outing(manager, title="Sortida inventada"), A.DONE)


@pytest.fixture
def reopened(done, treasurer, admin):  # noqa: F811
    """Sortida tancada al novembre; el període es tanca, hi arriba tard una comissió del banc i
    l'administració el reobre."""
    payment = paid_without_fee(done)
    first = closing.close_activity(done, by=treasurer, now=at(11, 20))
    november = period(NOV)
    period_closing.close(november, by=treasurer, now=at(12, 1))
    fee = treasury.record_fee(payment, 30, by=SYSTEM)
    reason = "Repartiment mal fet (inventat)."
    period_closing.reopen(november, by=admin, reason=reason, now=at(12, 2))
    return type("Reopened", (), dict(activity=done, period=november, payment=payment, fee=fee,
                                     first=first))  # fmt: skip


def test_ca_m09_26_a_late_bank_fee_stays_out_of_the_recomputed_margin(reopened, treasurer):  # noqa: F811
    fee = reopened.fee
    # RN-T31 i CA-M09-25: no es rebutja; entra al període obert amb la data de veritat al costat.
    assert (fee.value_date, fee.original_value_date) == (DEC_1, datetime.date(2026, 11, 13))
    allocation.allocate(boat_invoice(treasurer, 2500), [reopened.activity], "equal", by=treasurer)

    second = period_closing.recompute_margin(reopened.activity, by=treasurer)

    assert (reopened.first.margin_cents, second.margin_cents) == (6000, 6000 - 2500)
    assert second.breakdown["commissions_cents"] == 0
    assert list(period_closing.late_movements(reopened.activity, reopened.period)) == [fee]
    fee.refresh_from_db()  # reobrir no la mou (RN-M09-24)
    assert (fee.value_date, fee.original_value_date) == (DEC_1, datetime.date(2026, 11, 13))
    # Continua sent un ajust posterior, també després del recàlcul (RN-M09-07).
    assert closing.later_adjustments(second).margin_effect_cents == -30
    entry = AuditEntry.objects.get(action=period_closing.MARGIN_RECOMPUTED)
    assert entry.reason == "Repartiment mal fet (inventat)."


def test_rn_m09_07_what_enters_later_does_not_go_back_to_the_reopened_period(reopened, treasurer):  # noqa: F811
    """Una devolució del desembre compta al desembre, i un patrocini de novembre anul·lat al
    desembre continua al novembre (RN-T29)."""
    activity = reopened.activity
    record = sponsor(treasurer, activity, 1000, value_date=datetime.date(2026, 11, 18))
    treasury.reverse(
        record.movement, reason="No es va cobrar mai (inventat).", by=treasurer,
        value_date=datetime.date(2026, 12, 3),
    )  # fmt: skip
    refund = treasury.record_refund(
        reopened.payment, 2000, reason="Devolució tardana inventada.", by=SYSTEM
    )
    assert refund.value_date > reopened.period.ends_on and refund.original_value_date is None

    second = period_closing.recompute_margin(activity, by=treasurer)

    assert (second.income_enrolments_cents, second.other_direct_income_cents) == (6000, 1000)
    late = period_closing.late_movements(activity, reopened.period)
    assert set(late) == {reopened.fee, refund}
    adjustments = closing.later_adjustments(second)
    assert (adjustments.income_cents, adjustments.commissions_cents) == (-2000 - 1000, 30)
    # Marge congelat + ajust = el que hi ha de veritat ara.
    now = margins.activity_margin(activity, calc.REAL).margin_cents
    assert second.margin_cents + adjustments.margin_effect_cents == now == 6000 - 2000 - 30


def test_ca_m09_11_annulling_something_before_the_closing_is_an_adjustment(done, treasurer):  # noqa: F811
    """T-M04-08 i RN-M09-11: l'anul·lació d'una comissió, d'un patrocini i d'una despesa."""
    payment = paid_without_fee(done)
    fee = treasury.record_fee(payment, 30, by=SYSTEM)
    record = sponsor(treasurer, done, 1000)
    spent = boat_invoice(treasurer, 2500)
    allocation.allocate(spent, [done], "equal", by=treasurer)
    snapshot = closing.close_activity(done, by=treasurer)
    assert snapshot.margin_cents == 6000 + 1000 - 30 - 2500
    assert closing.later_adjustments(snapshot).margin_effect_cents == 0

    treasury.reverse(fee, reason="Comissió equivocada (inventat).", by=treasurer)
    treasury.reverse(record.movement, reason="No es va cobrar (inventat).", by=treasurer)
    bank = TreasuryAccount.objects.get(name="Banc principal")
    services.pay(spent, account=bank, value_date=timezone.localdate(), by=treasurer)
    services.annul(Expense.objects.get(pk=spent.pk), reason="Import malament.", by=treasurer)

    adjustments = closing.later_adjustments(snapshot)
    assert (adjustments.income_cents, adjustments.commissions_cents, adjustments.costs_cents) == (
        -1000, -30, -2500,
    )  # fmt: skip
    assert adjustments.margin_effect_cents == -1000 + 30 + 2500
    assert closing.current(done).margin_cents == 4470  # congelat


def test_rn_m09_04_a_late_rental_invoice_only_adds_the_deviation(  # noqa: F811
    done, treasurer, keeper, centre  # noqa: F811
):  # fmt: skip
    assignments.assign_rented(enrolled(done), kind("Jaquet"), centre, by=keeper)
    spent = boat_invoice(treasurer, 2600)
    rental = ExpenseCategory.objects.get(is_material_rental=True)
    Expense.objects.filter(pk=spent.pk).update(category=rental)
    snapshot = MarginSnapshot.objects.create(**_frozen(done, treasurer))
    assert snapshot.breakdown["rental"] == {"source": "estimated", "cents": 2500}
    allocation.allocate(Expense.objects.get(pk=spent.pk), [done], "equal", by=treasurer)
    assert closing.later_adjustments(snapshot).costs_cents == 100  # mai totes dues


# --- Corregir l'error que ha fet reobrir el període -----------------------------------------------


def close_and_reopen(activity, treasurer, admin, *, meanwhile=lambda: None):  # noqa: F811
    """Tanca l'activitat i el novembre, i l'administració el reobre el 6 de desembre."""
    first = closing.close_activity(activity, by=treasurer, now=at(11, 20))
    november = period(NOV)
    items = period_closing.checklist(november)
    reasons = {item["key"]: "Es mira el mes vinent (inventat)." for item in items}
    period_closing.close(november, by=treasurer, now=at(12, 1), exceptions=reasons)
    meanwhile()
    period_closing.reopen(november, by=admin, reason="Repartiment mal fet.", now=at(12, 6))
    return first, november


def test_rn_m09_16_the_wrong_allocation_is_corrected_while_the_period_is_reopened(
    done, treasurer, admin, manager  # noqa: F811
):  # fmt: skip
    """La factura es va repartir a l'activitat equivocada: es refà i el marge es recalcula."""
    right = opened(an_outing(manager, title="Una altra sortida"), A.DONE)
    spent = boat_invoice(treasurer, 2500)
    allocation.allocate(spent, [done], "equal", by=treasurer)
    first, november = close_and_reopen(done, treasurer, admin)

    allocation.allocate(spent, [right], "equal", by=treasurer)
    second = period_closing.recompute_margin(done, by=treasurer)
    assert (first.margin_cents, second.margin_cents) == (-2500, 0)
    # Ja recalculada, encara es pot tornar a corregir; amb el període tancat altre cop, no.
    allocation.allocate(spent, [done], "equal", by=treasurer)
    items = period_closing.checklist(november)
    reasons = {item["key"]: "Es mira el mes vinent (inventat)." for item in items}
    period_closing.close(november, by=treasurer, exceptions=reasons)
    with pytest.raises(services.ExpenseRejected, match="activitat tancada"):
        allocation.allocate(spent, [right], "equal", by=treasurer)


def test_the_activity_of_a_reopened_period_is_offered_again(login_as, reopened, treasurer):  # noqa: F811
    """A «Reparteix entre activitats» i a «Altres ingressos»; quan es torna a tancar, ja no."""
    activity = reopened.activity
    spent = boat_invoice(treasurer, 2500)
    client = login_as(treasurer, AREA_ADMIN)
    pages = [reverse("administration:expense_allocate", args=[spent.pk]),
             reverse("administration:other_income")]  # fmt: skip
    option = f'value="{activity.pk}"'

    def offered():  # a la llista de les obertes, que va abans de la de les tancades (ENC-096)
        return [
            option
            in main_of(client.get(page).content.decode()).split("ja tancada")[0].split(field)[-1]
            for page, field in zip(pages, ('name="activitats"', 'name="activity"'), strict=True)
        ]

    assert offered() == [True, True]
    data = {"criteri": "equal", "activitats": [activity.pk], f"import-{activity.pk}": "25,00"}
    assert client.post(pages[0], data).status_code == 303
    second = period_closing.recompute_margin(activity, by=treasurer)
    assert second.margin_cents == 6000 - 2500

    items = period_closing.checklist(reopened.period)
    reasons = {item["key"]: "Es mira el mes vinent (inventat)." for item in items}
    period_closing.close(reopened.period, by=treasurer, exceptions=reasons)
    assert offered() == [False, False]


@pytest.mark.parametrize("paid_first", [True, False])
def test_rn_t29_a_cost_annulled_after_the_period_stays_in_the_recomputed_margin(
    done, treasurer, admin, paid_first  # noqa: F811
):  # fmt: skip
    """Com un ingrés: l'anul·lació del desembre és un ajust del desembre, no del novembre."""
    spent = boat_invoice(treasurer, 2500)
    allocation.allocate(spent, [done], "equal", by=treasurer)
    if paid_first:
        bank = TreasuryAccount.objects.get(name="Banc principal")
        services.pay(spent, account=bank, value_date=datetime.date(2026, 11, 10), by=treasurer)

    def annul():
        services.annul(Expense.objects.get(pk=spent.pk), reason="Duplicada.", by=treasurer)

    first, _november = close_and_reopen(done, treasurer, admin, meanwhile=annul)
    second = period_closing.recompute_margin(done, by=treasurer)
    assert (first.margin_cents, second.margin_cents) == (-2500, -2500)
    assert closing.later_adjustments(second).margin_effect_cents == 2500
    assert margins.activity_margin(done, calc.REAL).margin_cents == 0


def test_a_cost_annulled_within_the_reopened_period_leaves_the_margin(done, treasurer, admin):  # noqa: F811
    spent = boat_invoice(treasurer, 2500)
    allocation.allocate(spent, [done], "equal", by=treasurer)
    bank = TreasuryAccount.objects.get(name="Banc principal")
    services.pay(spent, account=bank, value_date=datetime.date(2026, 11, 10), by=treasurer)
    close_and_reopen(done, treasurer, admin)
    services.annul(Expense.objects.get(pk=spent.pk), reason="Duplicada.", by=treasurer,
                   value_date=NOV[1])  # fmt: skip
    second = period_closing.recompute_margin(done, by=treasurer)
    assert second.margin_cents == 0
    assert closing.later_adjustments(second).margin_effect_cents == 0


def _frozen(activity, by):
    """El marge real d'ara com a congelat, sense els motius de tancament del 03."""
    margin = calc.compute(margins.real_inputs(activity), calc.REAL)
    names = ("income_enrolments_cents", "other_direct_income_cents", "direct_costs_cents",
             "material_cost_cents", "margin_cents", "margin_pct_tenths", "participants",
             "breakdown")  # fmt: skip
    return {
        "activity": activity, "closed_by": by, "closed_at": timezone.now(),
        **{name: getattr(margin, name) for name in names},
    }  # fmt: skip


# --- La pantalla ----------------------------------------------------------------------------------


def urls(activity):
    return (
        reverse("administration:activity_margin", args=[activity.pk]),
        reverse("administration:activity_margin_recompute", args=[activity.pk]),
    )


def test_the_treasurer_recomputes_from_the_activity_margin(login_as, reopened, treasurer):  # noqa: F811
    page, recompute = urls(reopened.activity)
    client = login_as(treasurer, AREA_ADMIN)
    html = main_of(client.get(page).content.decode())
    assert "Recalcula el marge" in html and "Moviments tardans" in html
    table = html.split("Moviments tardans", 1)[1]
    assert "Comissió" in table and "13/11/2026" in table and "01/12/2026" in table
    assert "-0,30" in table

    # Sense la casella, res.
    html = main_of(client.post(recompute, follow=True).content.decode())
    assert "Marca la casella" in html and MarginSnapshot.objects.count() == 1
    html = main_of(client.post(recompute, {"confirmo": "1"}, follow=True).content.decode())
    assert "Marge recalculat" in html and "Moviments tardans" in html
    assert closing.current(reopened.activity).supersedes == reopened.first


def test_only_mg7_recomputes_and_mg6_reads_the_late_movements(login_as, reopened, make_admin):  # noqa: F811
    page, recompute = urls(reopened.activity)
    board = login_as(make_admin(Role.Code.BOARD), AREA_ADMIN)
    html = main_of(board.get(page).content.decode())
    assert "Moviments tardans" in html and recompute not in html
    assert board.post(recompute, {"confirmo": "1"}).status_code == 404
    assert MarginSnapshot.objects.count() == 1


def test_without_a_reopened_period_there_is_nothing_to_recompute(login_as, done, treasurer):  # noqa: F811
    page, recompute = urls(done)
    client = login_as(treasurer, AREA_ADMIN)
    assert "Recalcula" not in main_of(client.get(page).content.decode())  # sense marge congelat
    closing.close_activity(done, by=treasurer, now=at(11, 20))
    november = period(NOV)
    assert "Recalcula" not in main_of(client.get(page).content.decode())  # obert, mai tancat
    period_closing.close(november, by=treasurer, now=at(12, 1))
    assert "Recalcula" not in main_of(client.get(page).content.decode())  # tancat
    html = main_of(client.post(recompute, {"confirmo": "1"}, follow=True).content.decode())
    assert "Només es recalcula el marge d&#x27;un període reobert." in html
    assert MarginSnapshot.objects.count() == 1


def test_once_the_period_is_closed_again_the_late_movements_are_still_shown(  # noqa: F811
    login_as, reopened, treasurer  # noqa: F811
):  # fmt: skip
    period_closing.recompute_margin(reopened.activity, by=treasurer)
    period_closing.close(reopened.period, by=treasurer, now=at(12, 3))
    page, recompute = urls(reopened.activity)
    html = main_of(login_as(treasurer, AREA_ADMIN).get(page).content.decode())
    assert "Moviments tardans" in html and recompute not in html
    with pytest.raises(ValidationError):
        period_closing.recompute_margin(reopened.activity, by=treasurer)


class TestTwoRecomputesAtOnce(CommittedDataTestCase):
    def test_each_one_replaces_the_one_before(self):
        """El pany de l'activitat: sense, el segon xocava amb `supersedes`, que és únic."""
        by = _committed_manager()
        for code in (Role.Code.TREASURER, Role.Code.ADMINISTRATOR):
            AccountRole.objects.create(admin_account=by, role=Role.objects.get(code=code))
        activity = opened(an_outing(by), A.DONE)
        closing.close_activity(activity, by=by, now=at(11, 20))
        november = period(NOV)
        period_closing.close(november, by=by, now=at(12, 1))
        period_closing.reopen(november, by=by, reason="Error inventat.", now=at(12, 2))

        def recompute():
            return period_closing.recompute_margin(activity, by=by).pk

        assert len(set(run_together([recompute, recompute]))) == 2
        assert MarginSnapshot.objects.filter(activity=activity).count() == 3
        current = MarginSnapshot.objects.get(activity=activity, superseded_by__isnull=True)
        assert closing.current(activity) == current
