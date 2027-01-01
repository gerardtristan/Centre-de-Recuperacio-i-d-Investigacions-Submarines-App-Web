"""Tresoreria del conjunt «any» (docs/guies/dades-demo-any.md, apartats 3.1 i 13.6)."""

import datetime

from apps.core import demo_year
from apps.core.imports import statement_lines
from apps.core.models import Department, Payment
from apps.treasury import demo_year_bank as bank_year
from apps.treasury.balances import balance
from apps.treasury.models import (
    CashCount,
    Movement,
    ProviderSettlement,
    ReconciliationUndo,
    StatementLineState,
    TreasuryAccount,
)

PENDING_AT_D = 7  # com a màxim: quatre del desembre, dues sense parella i la del 147


def check_els_departaments_i_els_centres_de_cost(year):
    assert Department.objects.filter(active=True).count() == 7  # i un de desactivat (19)
    assert year.get("cost_centre", "Escola/Cursos").department == year.get("department", "Escola")
    assert year.get("cost_centre", "General/Llicències")


def _loaded():
    """Una càrrega sense els plans del banc no té res a comprovar."""
    return CashCount.objects.exists()


def check_els_arqueigs_i_els_traspassos(year):
    if not _loaded():
        return
    counts, transfers, _cases = demo_year.tables("13.6")
    found = {c.counted_on: c.difference_cents for c in CashCount.objects.all()}
    assert found == {year.day(r["Dia"]): bank_year._signed(r["Diferència"]) for r in counts}
    for row in transfers:
        legs = Movement.objects.filter(concept=row["Concepte"], value_date=year.day(row["Dia"]))
        assert legs.count() == 2, row
        assert {leg.amount_cents for leg in legs} == {demo_year.cents(row["Import"])}, row


def check_el_banc_es_conciliat_fins_al_novembre(year):
    if not _loaded():
        return
    states = StatementLineState.objects.select_related("statement_line")
    statuses = StatementLineState.Status
    waiting = states.filter(
        status__in=(statuses.PENDING, statuses.PROPOSED), statement_line__in=statement_lines()
    )
    concepts = {state.statement_line.concept for state in waiting}
    assert {concept for _day, concept, _cents in bank_year.WITHOUT_MATCH} < concepts
    assert waiting.count() <= PENDING_AT_D, concepts
    until = bank_year.RECONCILED_UNTIL
    assert min(s.statement_line.value_date for s in waiting) > until
    assert waiting.filter(status=statuses.PROPOSED).exists()
    assert states.filter(status=statuses.EXCLUDED).count() == 2
    assert not bank_year._entries(demo_year.START, until)
    last = (
        states.filter(status=statuses.RECONCILED, statement_line__value_date__lte=until)
        .order_by("statement_line__pk").last()
    )  # fmt: skip
    bank = TreasuryAccount.objects.get(kind=TreasuryAccount.Kind.BANK)
    assert last.statement_line.balance_cents == balance(bank, until)
    assert ReconciliationUndo.objects.exists()


def check_les_liquidacions_i_la_comissio(year):
    """Un 1 % de cada quota amb targeta o Bizum ja liquidada, i res dels altres cobraments."""
    if not _loaded():
        return
    settlements = ProviderSettlement.objects
    assert set(settlements.values_list("status", flat=True)) == set(
        ProviderSettlement.Status.values
    )
    assert settlements.filter(status="to_review", review_closure=None).count() == 1
    assert settlements.earliest("settled_on").settled_on < datetime.date(2024, 10, 1)
    for fee in Movement.objects.filter(kind=Movement.Kind.FEE).select_related("payment__charge"):
        assert fee.payment.method in (Payment.Method.CARD, Payment.Method.BIZUM)
        assert fee.amount_cents == bank_year._fee(fee.payment) > 0
