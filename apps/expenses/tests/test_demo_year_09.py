"""Despeses, altres ingressos, voluntariat, ajuts, banc i caixa del conjunt «any»
(docs/guies/dades-demo-any.md, 13 i 16), amb una sola càrrega de tots els plans per a tot el
fitxer."""

import datetime
from collections import Counter

import pytest
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.models import Account
from apps.activities.models import Activity, Enrolment, EnvironmentalResult
from apps.activities.tests.test_demo_year import PASSWORD, SECRET, TODAY
from apps.core import demo_year
from apps.core.management.commands.seed_demo_data import YEAR_PLANS
from apps.core.models import AuditEntry, Person
from apps.equipment.models import EquipmentItem
from apps.expenses.models import Expense, ExpenseAllocation, OtherIncome, VolunteerHours
from apps.grants.models import GrantApplication, GrantExpenseLink, GrantRequirement
from apps.margins import calc
from apps.margins.models import Period
from apps.margins.services import activity_margin
from apps.members.models import Member
from apps.treasury import demo_year_bank
from apps.treasury.balances import balance
from apps.treasury.models import CashCount, Movement, StatementLineState, TreasuryAccount

pytestmark = pytest.mark.django_db
COLLECTED = 2_849_400  # 16.2: 28.529,00 €, menys la quota del 154


@pytest.fixture(scope="module")
def year(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock(), transaction.atomic():
        year = demo_year.Year(password=PASSWORD, totp_secret=SECRET, today=TODAY)
        for plan in YEAR_PLANS:
            plan(year)
        year.run()
        yield year
        transaction.set_rollback(True)


def day(moment):
    return timezone.localdate(moment)


def documented():
    return Expense.objects.exclude(invoice_number__startswith="PROVA-FED")


def collected(year) -> tuple[Counter, int]:
    """(cobrat per mes i columna de 16.2, la resta): la resta és el que la taula deixa fora, és a
    dir, el suplement del 146, el carnet físic del 135 i les activitats futures. El que s'ha
    tornat o retornat no hi és."""
    future = {year.get("activity", row["Codi"]).pk for row in demo_year.table("11")}
    enrolments = {
        row.charge_id: row.activity for row in Enrolment.objects.all().select_related("activity")
    }
    found, others = Counter(), 0
    income = Movement.objects.filter(kind="income").exclude(
        payment__in=Movement.objects.filter(kind__in=("refund", "return")).values("payment")
    )
    for row in income.select_related("payment__charge"):
        charge = row.payment.charge
        activity = enrolments.get(charge.pk)
        supplement = row.value_date == datetime.date(2026, 5, 18) and charge.kind == "fee"
        if charge.kind == "card" or supplement or (activity and activity.pk in future):
            others += row.amount_cents
            continue
        column = {"fee": "Quotes", "licence": "Llicències"}.get(charge.kind)
        column = column or ("Cursos" if activity.kind == "course" else "Sortides i trobades")
        found[f"{row.value_date:%m/%Y}", column] += row.amount_cents
    return found, others


def test_els_recomptes_del_document(year):
    """16.1, amb tot el conjunt carregat alhora."""
    pending = year.get("person", "305")  # la fitxa 157 (6.3)
    states = Counter(Member.objects.exclude(person=pending).values_list("status", flat=True))
    done, courses, future = (
        Activity.objects.filter(
            pk__in=[year.get("activity", row["Codi"]).pk for row in demo_year.table(section)]
        )
        for section in ("10.1", "9", "11")
    )
    attended = Enrolment.objects.filter(status=Enrolment.Status.CONFIRMED)
    results = EnvironmentalResult.objects.all()
    guests = [year.get("person", row["Ref."]).pk for row in demo_year.table("7")]
    kilos = sum(row.waste_grams for row in results) / 1000
    found = [
        states.total(),
        f"{states['active']}/{states['unpaid']}/{states['left']}",
        Person.objects.filter(pk__in=guests, member=None).count(),
        Account.objects.filter(kind=Account.Kind.ADMIN).count(),
        courses.count(),
        attended.filter(activity__in=courses).count(),
        done.count(),
        done.filter(outing_type__is_environmental=True).count(),
        attended.filter(activity__in=done).exclude(activity__status="cancelled").count(),
        f"{kilos:.2f} kg".replace(".", ","),
        len({name for row in results for name in row.species.splitlines()}),
        EquipmentItem.objects.count(),
        documented().count(),
        int(VolunteerHours.objects.aggregate(total=Sum("hours"))["total"]),
        future.count(),
    ]
    rows = demo_year.table("16.1")
    assert dict(zip((row["Què"] for row in rows), map(str, found), strict=True)) == {
        row["Què"]: row["Valor"] for row in rows
    }


def test_el_cobrat_per_mes_es_el_del_document(year):
    found, others = collected(year)
    *months, total = demo_year.table("16.2")
    written = {
        (row["Mes"], column): demo_year.cents(cents)
        for row in months
        for column, cents in row.items()
        if column not in ("Mes", "Total") and cents != "0,00 €"
    }
    assert sum(written.values()) == demo_year.cents(total["Total"])
    written["03/2026", "Quotes"] -= 3_500  # l'app no cobra quota al 154, exempt per edat (Q-002)
    assert found == written
    assert found.total() == COLLECTED
    assert others > 0


def test_les_50_despeses_tenen_la_data_l_import_i_l_estat_del_document(year):
    rows = demo_year.table("13.2")
    assert documented().count() == len(rows) == 50
    states = {"Pagada": "paid", "Per pagar": "to_pay", "Anul·lada": "annulled"}
    for row in rows:
        expense = year.get("expense", row["Ordre"])
        assert expense.invoice_date == day(expense.recorded_at) == year.day(row["Data"])
        assert expense.amount_cents == demo_year.cents(row["Import"])
        assert expense.status == states[row["Estat"]]
        assert expense.invoice_file_id and expense.invoice_masking_not_needed
        if expense.paid_movement:
            paid_on = expense.invoice_date + datetime.timedelta(days=5)
            assert expense.paid_movement.value_date == paid_on
            assert day(expense.paid_movement.recorded_at) == paid_on
    paid = documented().filter(status="paid").aggregate(total=Sum("amount_cents"))["total"]
    assert paid == 1_242_400


def test_cada_despesa_imputada_ho_es_del_tot(year):
    expected = {row["Imputada a"]: 0 for row in demo_year.table("13.2") if row["Imputada a"]}
    for row in demo_year.table("13.2"):
        if row["Imputada a"]:
            expected[row["Imputada a"]] += demo_year.cents(row["Import"])
    margins = demo_year.table("16.4")
    assert expected == {
        row["Codi"]: demo_year.cents(row["Despeses imputades"])
        for row in margins
        if row["Despeses imputades"] != "0,00 €"
    }
    for code, cents in expected.items():
        rows = ExpenseAllocation.objects.filter(activity=year.get("activity", code))
        assert rows.aggregate(total=Sum("amount_cents"))["total"] == cents, code


def test_el_marge_real_de_cada_activitat(year):
    """16.4. El cost d'ús del material del club (3.4), que el document no compta, a part; el
    lloguer de dos equips al centre (12.3), que tampoc no compta, l'app el suma al cost."""
    rented = {"S12": 4_400, "S21": 4_400}
    for row in demo_year.table("16.4"):
        margin = activity_margin(year.get("activity", row["Codi"]), calc.REAL)
        found = (margin.income_enrolments_cents, margin.direct_costs_cents)
        income, costs = (demo_year.cents(row[key]) for key in ("Cobrat", "Despeses imputades"))
        assert found == (income, costs + rented.get(row["Codi"], 0)), row["Codi"]
        assert margin.margin_cents == found[0] - found[1] - margin.material_cost_cents


def test_els_altres_ingressos_i_les_hores_de_voluntariat(year):
    assert OtherIncome.objects.count() == 6
    assert OtherIncome.objects.aggregate(total=Sum("amount_cents"))["total"] == 827_600
    assert VolunteerHours.objects.aggregate(total=Sum("hours"))["total"] == 160
    assert {day(row.recorded_at) for row in VolunteerHours.objects.all()} == {
        year.day(row["Data"]) for row in demo_year.table("13.5")
    }


def test_la_federacio_cobra_les_llicencies_tramitades(year):
    """16.3: sense les incloses als cursos."""
    paid = Expense.objects.filter(invoice_number__startswith="PROVA-FED", status="paid")
    assert paid.aggregate(total=Sum("amount_cents"))["total"] == 280_000
    assert [row.amount_cents for row in paid.order_by("invoice_date")][-1] == 15_500


def test_els_quatre_ajuts(year):
    found = {code: year.get("grant", code) for code in ("J1", "J2", "J3", "J4")}
    assert {code: row.status for code, row in found.items()} == {
        "J1": "granted", "J2": "preparing", "J3": "denied", "J4": "detected",
    }  # fmt: skip
    j1 = found["J1"]
    links = GrantExpenseLink.objects.filter(application=j1)
    assert links.aggregate(total=Sum("amount_cents"))["total"] == 118_200
    assert j1.amount_granted_cents - 118_200 == 131_800
    assert j1.submitted_on == datetime.date(2026, 2, 20)
    assert GrantRequirement.objects.get().application == j1
    assert [d.ready for d in found["J2"].documents.order_by("pk")] == [True, True, False, False]
    assert found["J2"].call.closes_on == TODAY + datetime.timedelta(days=25)
    assert GrantApplication.objects.count() == 4


def test_el_banc_es_conciliat_fins_al_novembre_i_te_sis_linies_al_desembre(year):
    states = StatementLineState.objects.select_related("statement_line")
    pending = states.exclude(status="reconciled").order_by("statement_line__value_date")
    assert pending.count() == 6
    assert {s.statement_line.value_date.month for s in pending} == {12}
    orphans = {concept: cents for _day, concept, cents in demo_year_bank.WITHOUT_MATCH}
    amounts = {s.statement_line.concept: s.statement_line.amount_cents for s in pending}
    assert orphans.items() <= amounts.items()
    bank = TreasuryAccount.objects.get(kind="bank")
    until = datetime.date(2026, 11, 30)
    assert not demo_year_bank._entries(demo_year.START, until)
    last = states.filter(status="reconciled").order_by("statement_line__pk").last()
    assert last.statement_line.balance_cents == balance(bank, until)


def test_la_caixa_quadra_i_l_exercici_de_2025_es_tancat(year):
    counts = CashCount.objects.order_by("counted_on")
    assert [count.difference_cents for count in counts] == [0, 0, 0, 0, -500]
    closed = Period.objects.filter(status="closed").order_by("starts_on")
    assert (closed.first().starts_on, closed.last().ends_on) == (
        demo_year.START, datetime.date(2025, 12, 31),
    )  # fmt: skip
    entries = AuditEntry.objects.filter(action="margins.period_closed")
    assert {day(entry.created_at) for entry in entries} == {datetime.date(2026, 1, 31)}
    assert Period.objects.filter(status="open").count() == 12


def test_el_saldo_final_es_el_del_document(year):
    """16.3. Les targetes del desembre encara són al proveïdor: el saldo és el de tots els
    comptes, sense els cobraments que el document deixa fora."""
    balances = {
        (row.kind, row.provider_code): balance(row, TODAY) for row in TreasuryAccount.objects.all()
    }
    assert balances["transit", "sepa_remittance"] == 0
    _found, others = collected(year)
    documented_cents = demo_year.cents(demo_year.table("16.3")[-1]["Import"].replace("*", ""))
    assert documented_cents == 2_157_600
    assert sum(balances.values()) - others == documented_cents - 3_500  # la quota del 154
