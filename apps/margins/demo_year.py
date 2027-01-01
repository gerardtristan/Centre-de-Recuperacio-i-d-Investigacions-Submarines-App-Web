"""Tancaments del conjunt «any» (docs/guies/dades-demo-any-diners.md, 13.8): les activitats, deu
dies després d'acabar, els períodes, un per mes, que és la durada d'inici de l'app (VC-32), i els
costos previstos."""

import datetime

from apps.activities import demo_year as courses
from apps.activities import demo_year_outings as outings
from apps.core import demo_year
from apps.expenses.models import ExpenseCategory
from apps.treasury.demo_year import months

from . import closing, period_closing, planned
from .models import Period

TREASURER = "tresorer-demo"
CLOSED_AFTER = datetime.timedelta(10)


def plan(year):
    for first, _last in months(year):
        year.at(first, "09:15", open_period, year)
    periods, planned_costs = demo_year.tables("13.8")
    for row in periods:
        year.at(row["Data"], demo_year.DEFAULT_TIME, FACTS[row["Fet"]], year, row)
    for row in planned_costs:
        year.at(row["Data"], "13:30", foresee, year, row)
    plan_closings(year, courses, outings)


def plan_closings(year, *modules):
    for module in modules:
        for code, last in module.closed(year):
            year.at(last + CLOSED_AFTER, "20:00", close_activity, year, code)


def close_activity(year, code):
    closing.close_activity(year.get("activity", code), by=year.get("admin", TREASURER))


def open_period(year):
    period_closing.create_next(by=year.get("admin", TREASURER), starts_on=demo_year.START)


def _periods(row):
    """«09/2024 a 12/2024», o un sol mes, del primer a l'últim."""
    first, _a, last = row["Períodes"].partition(" a ")
    first, last = (datetime.datetime.strptime(m, "%m/%Y").date() for m in (first, last or first))
    return Period.objects.filter(starts_on__range=(first, last)).order_by("starts_on")


def close_periods(year, row):
    """Només passa com a excepció la despesa que diu el detall: si falta res més, el fet falla i
    diu què."""
    expense = row["Detall"] and f"expense_without_invoice:{year.get('expense', row['Detall']).pk}"
    for period in _periods(row):
        keys = {item["key"] for item in period_closing.checklist(period)}
        exceptions = {expense: row["Motiu"]} if expense in keys else {}
        period_closing.close(period, by=year.get("admin", TREASURER), exceptions=exceptions)


def reopen(year, row):
    period_closing.reopen(
        _periods(row).get(), by=year.get("admin", "admin-demo"), reason=row["Motiu"]
    )


def recompute(year, row):
    period_closing.recompute_margin(
        year.get("activity", row["Detall"]), by=year.get("admin", TREASURER)
    )


FACTS = {"Tancar": close_periods, "Reobrir": reopen, "Recalcular": recompute}


def foresee(year, row):
    planned.set_planned_cost(
        year.get("activity", row["Activitat"]),
        ExpenseCategory.objects.get(name=row["Categoria"]),
        demo_year.cents(row["Import"]), by=year.get("admin", TREASURER), note=row["Nota"],
    )  # fmt: skip
