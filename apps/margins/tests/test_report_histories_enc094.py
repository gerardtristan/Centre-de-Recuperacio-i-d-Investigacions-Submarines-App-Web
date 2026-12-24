"""ENC-094: històries a l'atzar, amb llavor fixa, de pagaments, factures, repartiments, anul·lacions
i períodes que es tanquen i es reobren. Després de cada pas, la suma dels informes de tots els mesos
és el marge real d'ara (RN-M09-07), i cap mes tancat no canvia (RN-T29). De la revisió independent
del lot V. Només dades inventades.

Amb el codi d'abans, un mes tancat canviava en aquestes tres llavors. Una altra (la 1008) troba el
límit declarat a `reports._allocated`."""

import datetime
import random

import pytest
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.activities.models import Activity
from apps.activities.tests.helpers import an_outing
from apps.activities.tests.test_attendance import enrolled, opened
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments
from apps.equipment.tests.test_assignments import keeper, kind, manager  # noqa: F401 (fixtures)
from apps.equipment.tests.test_rental_charges import centre  # noqa: F401 (fixture)
from apps.expenses import allocation, services
from apps.expenses.models import Expense, ExpenseAllocation, OtherIncome
from apps.margins import closing, period_closing
from apps.margins.models import MarginSnapshot, Period
from apps.margins.tests.test_closing import SYSTEM
from apps.margins.tests.test_direct_income_enc088 import sponsor
from apps.margins.tests.test_period_closing import DEC, NOV, admin, period, treasurer  # noqa: F401
from apps.margins.tests.test_recompute_enc089 import _frozen, paid_without_fee
from apps.margins.tests.test_report_adjustments_enc094 import (
    OCT,
    PERIODS,
    close,
    on,
    real,
    report,
    spend,
)
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount
from apps.treasury.tests import test_record_income

BEFORE = (datetime.date(2026, 7, 1), datetime.date(2026, 9, 30))


def without_activity() -> int:
    """El que no és de cap activitat: ingressos menys la part de les despeses sense repartir."""
    spent = Expense.objects.filter(status=Expense.Status.PAID)
    parts = ExpenseAllocation.objects.filter(expense__in=spent)
    incomes = OtherIncome.objects.filter(activity=None, movement__reversal=None)
    s, p, i = (q.aggregate(t=Sum("amount_cents"))["t"] or 0 for q in (spent, parts, incomes))
    return i - (s - p)


@pytest.mark.django_db
@pytest.mark.parametrize("seed", [1010, 1019, 1027])
def test_random_histories(seed, monkeypatch, manager, treasurer, admin, keeper, centre):  # noqa: F811
    rng = random.Random(seed)  # noqa: S311 (cap ús de seguretat)
    acts = [opened(an_outing(manager, title=f"S{n}"), Activity.Status.DONE) for n in range(3)]
    assignments.assign_rented(enrolled(acts[0], "Llogat"), kind("Jaquet"), centre, by=keeper)
    for days in (OCT, NOV, DEC):
        period(days)
    bank = TreasuryAccount.objects.get(name="Banc principal")
    payments, sponsors, spends, log, frozen = [], [], [], [], {}
    day = datetime.date(2026, 10, 20)

    def closed():
        return [a for a in acts if MarginSnapshot.objects.filter(activity=a).exists()]

    def past():
        return day - datetime.timedelta(days=rng.randrange(25))

    def pay():  # cobrat avui
        monkeypatch.setattr(test_record_income, "PAID_AT", timezone.now())
        payments.append(paid_without_fee(rng.choice(acts), rng.choice([4500, 6000])))

    def fee():
        treasury.record_fee(payments.pop(), 30, by=SYSTEM)

    def refund():
        treasury.record_refund(rng.choice(payments), 700, reason="Inventat.", by=SYSTEM)

    def income():
        activity = rng.choice([*acts, None])
        sponsors.append(sponsor(treasurer, activity, rng.choice([900, 1100]), value_date=past()))

    def reverse_income():
        when = rng.choice([None, past()])
        movement = rng.choice(sponsors).movement
        treasury.reverse(movement, reason="Inventat.", by=treasurer, value_date=when)

    def expense():
        amount, activity = rng.randrange(1000, 3000), rng.choice([*acts, None])
        flags = {"rental": rng.random() < 0.4, "pay": rng.random() < 0.6}
        spends.append(spend(treasurer, amount, past(), activity, **flags))

    def pay_expense():
        spent = Expense.objects.get(pk=rng.choice(spends).pk)
        services.pay(spent, account=bank, value_date=past(), by=treasurer)

    def allocate():
        spent = Expense.objects.get(pk=rng.choice(spends).pk)
        part = spent.amount_cents // rng.choice([2, 3])
        amounts = {a: part for a in rng.sample(acts, rng.choice([1, 1, 2]))}
        allocation.allocate(spent, None, "manual", by=treasurer, amounts=amounts)

    def annul():
        when = rng.choice([None, past()])
        services.annul(rng.choice(spends), reason="Inventat.", by=treasurer, value_date=when)

    def close_activity():
        activity = rng.choice([a for a in acts if a not in closed()])
        activity.refresh_from_db()
        try:
            with transaction.atomic():
                closing.close_activity(activity, by=treasurer)
        except closing.ClosingBlocked:  # la del lloguer
            MarginSnapshot.objects.create(**_frozen(activity, treasurer))

    def close_period():
        first = Period.objects.filter(status=Period.Status.OPEN, ends_on__lt=day)
        first = first.earliest("starts_on")
        close(first, treasurer)
        days = (first.starts_on, first.ends_on)
        frozen[days] = report(days).total_cents

    def reopen():
        last = Period.objects.filter(status=Period.Status.CLOSED).latest("starts_on")
        period_closing.reopen(last, by=admin, reason="Un error (inventat).")
        del frozen[last.starts_on, last.ends_on]

    def recompute():
        period_closing.recompute_margin(rng.choice(closed()), by=treasurer)

    steps = [pay, pay, fee, refund, income, reverse_income, expense, expense, pay_expense,
             allocate, allocate, annul, close_activity, close_activity, close_period, close_period,
             reopen, reopen, *[recompute] * 5, *[allocate] * 8, expense]  # fmt: skip
    for minute in range(45):
        day += datetime.timedelta(days=rng.choice([0, 0, 1, 2, 4]))
        if day > datetime.date(2027, 1, 25):
            break
        step = rng.choice(steps)
        with on(day.month, day.day, day.year) as clock:
            clock.moment += datetime.timedelta(minutes=minute)
            try:
                with transaction.atomic():
                    step()
            except (ValidationError, IndexError, Period.DoesNotExist):
                continue  # ara no es pot fer: es rebutja i res no canvia
        log.append(f"{day} {step.__name__}")
        now = {days: report(days).total_cents for days in (BEFORE, *PERIODS)}
        assert sum(now.values()) == sum(map(real, closed())) + without_activity(), ", ".join(log)
        for days, cents in frozen.items():
            assert now[days] == cents, f"{days}: {', '.join(log)}"
