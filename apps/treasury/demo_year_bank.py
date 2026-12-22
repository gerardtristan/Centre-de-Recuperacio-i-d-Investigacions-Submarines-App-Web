"""Banc i caixa del conjunt «any» (docs/guies/dades-demo-any.md, 13.6): liquidacions setmanals del
proveïdor, un extracte cada mes conciliat fins al 30/11/2026, el del desembre sense casar, arqueigs
i traspàs. Cap import no és escrit aquí, tret dels de l'apartat: cada fet llegeix els moviments que
troba a la base."""

import datetime
from types import SimpleNamespace

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone

from apps.core import audit
from apps.core.imports import statement_lines
from apps.core.models import Payment

from . import reconciliation, services, settlements
from .balances import balance
from .demo_data import _csv, _import
from .demo_year import months
from .models import Movement, ProviderSettlement, SettlementItem, TreasuryAccount
from .settlements import SettlementData, SettlementLine

TREASURER = "tresorer-demo"
A_DAY, A_WEEK = datetime.timedelta(days=1), datetime.timedelta(days=7)
FIRST_FRIDAY = datetime.date(2025, 9, 5)
RECONCILED_UNTIL = datetime.date(2026, 11, 30)
COUNTS = ("31/12/2025", "31/03/2026", "30/06/2026", "30/09/2026")
WITHOUT_MATCH = (
    (datetime.date(2026, 12, 1), "COMISSIO MANTENIMENT COMPTE", -450),
    (datetime.date(2026, 12, 2), "TRANSFERENCIA REBUDA: sortida ullastres", 3_800),
)
ANY_AMOUNT = 10**12


def plan(year):
    friday = FIRST_FRIDAY
    while friday <= year.today:
        year.at(friday, "08:00", settle, year)
        friday += A_WEEK
    for first, last in months(year):
        if last <= RECONCILED_UNTIL:
            year.at(last + A_DAY, "10:00", reconcile, year, first, last)
    for day in COUNTS:
        year.at(day, "21:00", count_cash, year)
    year.at("30/11/2026", "21:00", count_cash, year, -500, "Canvi mal tornat")
    year.at("01/12/2026", "13:00", bring_cash_to_the_bank, year)
    year.at("08/12/2026", "10:00", import_december, year)


def _account(kind, **filters):
    return TreasuryAccount.objects.get(kind=kind, **filters)


def _bank():
    return _account(TreasuryAccount.Kind.BANK)


def _transit():
    return _account(TreasuryAccount.Kind.TRANSIT, provider_code=settings.PAYMENTS_PROVIDER)


# --- Liquidacions del proveïdor -----------------------------------------------------------------


def _unsettled(until):
    """Cobraments amb targeta i Bizum que el proveïdor encara no ha abonat ni s'han tornat."""
    payments = Payment.objects.filter(
        movements__account=_transit(),
        movements__kind=Movement.Kind.INCOME,
        movements__value_date__lte=until,
    ).exclude(pk__in=SettlementItem.objects.values("payment"))
    return [row for row in payments.order_by("pk") if not services._given_back(row)]


def settle(year):
    """L'abonament del divendres. Sense comissió: el document no en compta cap."""
    today = timezone.localdate()
    lines = tuple(
        SettlementLine(row.provider_reference, row.amount_cents) for row in _unsettled(today)
    )
    if not lines:
        return
    total = sum(line.amount_cents for line in lines)
    data = SettlementData(f"LIQ-{today:%Y%m%d}", today, total, 0, total, lines)
    settlements.record_settlement(
        settings.PAYMENTS_PROVIDER, data, by=audit.system("seed_demo_data")
    )


def _received(until):
    return ProviderSettlement.objects.filter(
        status=ProviderSettlement.Status.RECEIVED, settled_on__lte=until
    ).exclude(source=ProviderSettlement.Source.REMITTANCE)


def _deduct_refunds(until, by):
    """El proveïdor es cobra del banc les devolucions de cobraments que ja havia abonat: és el que
    li falta al trànsit."""
    waiting = _received(until).aggregate(total=Sum("net_cents"))["total"] or 0
    waiting += sum(row.amount_cents for row in _unsettled(until))
    owed = waiting - balance(_transit(), until)
    if owed > 0:
        services.transfer_legs(
            _bank(), _transit(), owed, value_date=until, by=by,
            concept="Devolucions descomptades pel proveïdor",
        )  # fmt: skip


# --- Extractes ----------------------------------------------------------------------------------


def _entries(first, last) -> list[tuple]:
    """(dia, concepte, cèntims, liquidació o moviment) del que el banc té per casar."""
    found = [
        (row.settled_on, f"ABONAMENT LIQUIDACIO TPV {row.external_id}", row.net_cents, row)
        for row in _received(last)
    ]
    for sign in (1, -1):
        movements = reconciliation.matchable_movements(
            SimpleNamespace(amount_cents=sign * ANY_AMOUNT)
        )
        found += [
            (row.value_date, f"{row.concept.replace(';', ',')} · {row.pk}",
             sign * row.amount_cents, row)
            for row in movements.filter(value_date__range=(first, last))
        ]  # fmt: skip
    return sorted(found, key=lambda entry: (entry[0], entry[3].pk))


def _statement(entries, last, by):
    """Importa l'extracte i en torna les línies, en el mateix ordre."""
    closing = balance(_bank(), last) + sum(
        entry[2] for entry in entries if isinstance(entry[-1], ProviderSettlement)
    )
    today = timezone.localdate()
    rows = [((today - day).days, concept, cents) for day, concept, cents, *_source in entries]
    opening = closing - sum(cents for _days, _concept, cents in rows)
    batch = _import(_csv(today, rows, opening=opening), by)
    return statement_lines(batch).order_by("pk")


def reconcile(year, first, last):
    """El tresorer importa l'extracte del mes passat i en casa totes les línies."""
    by = year.get("admin", TREASURER)
    _deduct_refunds(last, by)
    entries = _entries(first, last)
    if not entries:
        return
    for line, (*_row, source) in zip(_statement(entries, last, by), entries, strict=True):
        if isinstance(source, ProviderSettlement):
            settlements.confirm_line(line, source.pk, by=by)
        else:
            reconciliation.match_movements(line, [source.pk], by=by)


def import_december(year):
    """Sis línies sense casar: les quatre primeres del mes i les dues que no tenen parella."""
    entries = _entries(RECONCILED_UNTIL + A_DAY, timezone.localdate() - A_DAY)[:4]
    last = entries[-1][0]
    entries = sorted([*entries, *WITHOUT_MATCH], key=lambda entry: entry[0])
    _statement(entries, last, year.get("admin", TREASURER))


# --- Caixa --------------------------------------------------------------------------------------


def count_cash(year, difference=0, reason=""):
    cash, today = _account(TreasuryAccount.Kind.CASH), timezone.localdate()
    services.record_cash_count(
        cash, balance(cash, today) + difference, counted_on=today,
        by=year.get("admin", TREASURER), adjustment_reason=reason,
    )  # fmt: skip


def bring_cash_to_the_bank(year):
    services.record_transfer(
        _account(TreasuryAccount.Kind.CASH), _bank(), 10_000, value_date=timezone.localdate(),
        concept="Ingrés de la caixa al banc", by=year.get("admin", TREASURER),
    )  # fmt: skip
