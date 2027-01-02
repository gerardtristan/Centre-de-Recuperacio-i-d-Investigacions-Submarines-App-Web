"""Banc i caixa del conjunt «any» (docs/guies/dades-demo-any.md, 13.6): liquidacions setmanals del
proveïdor, un extracte cada mes conciliat fins al 30/11/2026, el del desembre sense casar, arqueigs,
traspassos i un cas de cada estat. Cada fet llegeix els moviments que troba a la base."""

import datetime
import re
import unicodedata
from types import SimpleNamespace

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone

from apps.core import audit, demo_year
from apps.core.imports import bank_statement, statement_lines
from apps.core.models import Charge, Payment

from . import reconciliation, references, services, settlements
from .balances import balance
from .demo_data import _csv, _import, _norma43
from .demo_year import months
from .models import Movement, ProviderSettlement, SettlementItem, TreasuryAccount
from .settlements import SettlementData, SettlementLine

TREASURER = "tresorer-demo"
A_DAY, A_WEEK = datetime.timedelta(days=1), datetime.timedelta(days=7)
FIRST_FRIDAY = datetime.date(2024, 9, 6)
FEE_PERCENT = 1  # només de les quotes
RECONCILED_UNTIL = datetime.date(2026, 11, 30)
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
    year.at("08/12/2026", "10:00", import_december, year)
    counts, transfers, cases = demo_year.tables("13.6")
    for row in counts:
        year.at(row["Dia"], "21:00", count_cash, year, _signed(row["Diferència"]), row["Motiu"])
    for row in transfers:
        year.at(row["Dia"], "13:00", transfer, year, row)
    for row in cases:
        year.at(row["Dia"], "19:00", CASES[row["Cas"]], year, row["Línia o soci"], row["Motiu"])


def _signed(amount):
    return demo_year.cents(amount.removeprefix("-")) * (-1 if amount.startswith("-") else 1)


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


def _fee(payment):
    quota = hasattr(payment.charge, "annual_fee")
    return payment.amount_cents * FEE_PERCENT // 100 if quota else 0


def settle(year):
    """L'abonament del divendres, amb la comissió de les quotes detallada."""
    today = timezone.localdate()
    lines = tuple(
        SettlementLine(row.provider_reference, row.amount_cents, _fee(row))
        for row in _unsettled(today)
    )
    if not lines:
        return
    total = sum(line.amount_cents for line in lines)
    fees = sum(line.fee_cents for line in lines)
    data = SettlementData(f"LIQ-{today:%Y%m%d}", today, total, fees, total - fees, lines)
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
    waiting = _received(until).aggregate(total=Sum("gross_cents"))["total"] or 0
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


def transfer(year, row):
    accounts = {"Banc": _bank(), "Caixa": _account(TreasuryAccount.Kind.CASH)}
    services.record_transfer(
        accounts[row["De"]], accounts[row["A"]], demo_year.cents(row["Import"]),
        value_date=timezone.localdate(), concept=row["Concepte"], by=year.get("admin", TREASURER),
    )  # fmt: skip


def reverse_adjustment(year, day, reason):
    adjustment = Movement.objects.get(
        kind=Movement.Kind.CASH_ADJUSTMENT, value_date=year.day(day)
    )  # fmt: skip
    services.reverse(adjustment, reason=reason, by=year.get("admin", TREASURER))


# --- Un cas de cada estat -----------------------------------------------------------------------


def _lines(year, *rows):
    """Un extracte d'avui amb aquestes línies (concepte, cèntims)."""
    today = timezone.localdate()
    data = _csv(today, [(0, *row) for row in rows], opening=balance(_bank(), today))
    return list(statement_lines(_import(data, year.get("admin", TREASURER))).order_by("pk"))


def exclude_lines(year, _rows, reason):
    lines = _lines(
        year, ("ABONAMENT PER ERROR", 2_500), ("RETROCESSIO ABONAMENT PER ERROR", -2_500)
    )
    for line in lines:
        reconciliation.exclude(line, reason=reason, by=year.get("admin", TREASURER))


def undo_statement(year, _format, reason):
    by = year.get("admin", TREASURER)
    batch = _import(_norma43(timezone.localdate(), [(1, "ABONAMENT INTERESSOS", 1_240)]), by)
    bank_statement.undo(batch, by=by, reason=reason)


def settlement_to_review(year, external_id, _note=""):
    """D'un cobrament que la plataforma no coneix: no s'hi pot casar res."""
    data = SettlementData(
        external_id, timezone.localdate(), 2_000, 0, 2_000,
        (SettlementLine(f"ORDRE-{external_id}", 2_000, 0),),
    )  # fmt: skip
    return settlements.record_settlement(
        settings.PAYMENTS_PROVIDER, data, by=audit.system("seed_demo_data")
    )


def settlement_closed(year, external_id, note):
    settlement = settlement_to_review(year, external_id)
    settlements.close_review(settlement, note=note, by=year.get("admin", TREASURER))


def _card_by_transfer(year, written):
    """El soci demana el carnet físic i el paga sense la referència: (càrrec, línia)."""
    from apps.members.demo_year_cases import order_physical_card

    code, name = written.split(" ", 1)
    charge = order_physical_card(year, code).charge
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().upper()
    return charge, *_lines(year, (f"TRANSFERENCIA DE {plain}", charge.amount_cents))


def match_by_hand(year, written, reason):
    charge, line = _card_by_transfer(year, written)
    reconciliation.match(line, [charge.pk], reason=reason, by=year.get("admin", TREASURER))


def exclude_and_recover(year, written, reason):
    by = year.get("admin", TREASURER)
    charge, line = _card_by_transfer(year, written)
    reconciliation.exclude(line, reason="No es reconeix", by=by)
    reconciliation.undo_exclusion(line, reason=reason, by=by)
    reconciliation.match(line, [charge.pk], reason=reason, by=by)


def undo_and_match_again(year, written, reason):
    by, other = year.get("admin", TREASURER), re.search(r"\((\d+)\)", reason)[1]
    charge, line = _card_by_transfer(year, written)
    wrong = Charge.objects.get(
        kind=charge.kind, person=year.get("person", other), status=Charge.Status.PENDING
    )
    mistaken = reconciliation.match(line, [wrong.pk], reason="Import del carnet físic", by=by)
    reconciliation.undo(mistaken, reason=reason, by=by)
    reconciliation.match(line, [charge.pk], reason=reason, by=by)


def transfer_arrives(year, written, _detail):
    person = year.get("person", written.split(" ", 1)[0])
    charge = Charge.objects.filter(person=person, status=Charge.Status.PENDING).latest("pk")
    _lines(year, (f"TRANSFERENCIA {references.transfer_reference(charge)}", charge.amount_cents))


CASES = {
    "Ajust d'arqueig anul·lat": reverse_adjustment,
    "Línies excloses": exclude_lines,
    "Extracte desfet": undo_statement,
    "Liquidació a revisar": settlement_to_review,
    "Liquidació a revisar, tancada": settlement_closed,
    "Casada a mà": match_by_hand,
    "Exclosa, recuperada i casada a mà": exclude_and_recover,
    "Conciliació desfeta i tornada a casar": undo_and_match_again,
    "Proposada per la referència": transfer_arrives,
}
