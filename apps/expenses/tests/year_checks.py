"""Despeses, altres ingressos i voluntariat del conjunt «any»
(docs/guies/dades-demo-any-diners.md, 13.1 a 13.3, 13.5 i 13.7). Les executa
`apps/core/tests/test_demo_year_full.py`, amb una sola càrrega per a totes les apps."""

import datetime
from collections import Counter

from django.db.models import Case, F, Sum, When
from django.utils import timezone

from apps.core import demo_year
from apps.expenses import documents, services
from apps.expenses.demo_year import ACTIONS, METHODS, TO_REVIEW
from apps.expenses.models import (
    DocumentIllegibleMark,
    Expense,
    ExpenseAllocation,
    ExpenseCategory,
    OtherIncome,
    Supplier,
    VolunteerHours,
)
from apps.treasury.models import Movement

STATES = {"Pagada": "paid", "Per pagar": "to_pay", "Anul·lada": "annulled"}


def _day(moment):
    return timezone.localdate(moment)


def _written(what) -> set[str]:
    return {row["Ordre"] for row in demo_year.table("13.7") if row["Què li passa"] == what}


def _found(year, expenses) -> set[str]:
    """Les ordres de 13.2 d'aquestes despeses, sense les de la federació."""
    codes = {year.get("expense", row["Ordre"]).pk: row["Ordre"] for row in demo_year.table("13.2")}
    return {codes[expense.pk] for expense in expenses if expense.pk in codes}


def check_les_despeses_tenen_la_data_l_import_i_l_estat_del_document(year):
    rows = demo_year.table("13.2")
    assert Expense.objects.exclude(invoice_number__startswith="PROVA-FED").count() == len(rows)
    for row in rows:
        expense = year.get("expense", row["Ordre"])
        assert expense.invoice_date == _day(expense.recorded_at) == year.day(row["Data"])
        assert expense.amount_cents == demo_year.cents(row["Import"]), row["Ordre"]
        assert expense.department.name == row["Departament"], row["Ordre"]
        assert expense.status == STATES[row["Estat"]], row["Ordre"]
        if expense.paid_movement:
            paid_on = expense.invoice_date + datetime.timedelta(days=5)
            assert expense.paid_movement.value_date == paid_on
            assert _day(expense.paid_movement.recorded_at) == paid_on, row["Ordre"]


def check_els_documents_que_falten_son_els_del_document(year):
    illegible = {
        row.expense_id for row in DocumentIllegibleMark.objects.filter(replaced_at__isnull=True)
    }
    assert len(illegible) == 2 and DocumentIllegibleMark.objects.count() == 3
    replaced = _written("Factura il·legible") & _written("Arriba la factura")
    assert _found(year, services.without_invoice()) == (
        _written("Sense factura") | _written("Factura il·legible") - replaced
    )
    assert _found(year, documents.without_payment_proof()) == (
        _written("Sense comprovant") | _written("Comprovant il·legible")
    )
    assert _found(year, [expense for expense, _what in documents.pending_masking()]) == _written(
        TO_REVIEW
    )
    masked = Expense.objects.filter(payment_proof_masked_file__isnull=False)
    assert _found(year, masked) == _written("Comprovant amb còpia tapada")


def check_els_repartiments(year):
    """Les d'una sola activitat, senceres; les de 13.7, entre les que diu i amb el seu criteri."""
    for row in demo_year.table("13.2"):
        if row["Imputada a"]:
            part = ExpenseAllocation.objects.get(expense=year.get("expense", row["Ordre"]))
            assert part.activity_id == year.get("activity", row["Imputada a"]).pk, row["Ordre"]
            assert part.amount_cents == demo_year.cents(row["Import"]), row["Ordre"]
    for row in demo_year.table("13.7"):
        if method := METHODS.get(row["Què li passa"]):
            parts = ExpenseAllocation.objects.filter(expense=year.get("expense", row["Ordre"]))
            assert {part.method for part in parts} == {method}
            codes = [part.partition(":")[0] for part in row["Detall"].split("; ")]
            assert {part.activity_id for part in parts} == {
                year.get("activity", code).pk for code in codes
            }
    assert set(METHODS) <= set(ACTIONS)


def check_els_altres_ingressos_i_les_hores_de_voluntariat(year):
    rows = demo_year.table("13.3")
    assert OtherIncome.objects.count() == len(rows)
    assert OtherIncome.objects.aggregate(total=Sum("amount_cents"))["total"] == sum(
        demo_year.cents(row["Import"]) for row in rows
    )
    assert OtherIncome.objects.filter(activity__isnull=False).count() == sum(
        bool(row["Activitat"]) for row in rows
    )
    expected = Counter(
        (year.day(row["Data"]), int(row["Hores"]), row["Funció"], row["Departament"])
        for row in demo_year.table("13.5")
    )
    found = Counter(
        (_day(row.recorded_at), row.hours, row.role_label, row.department.name)
        for row in VolunteerHours.objects.select_related("department")
    )
    assert found == expected, f"de més {found - expected}, falten {expected - found}"


def check_les_llistes_tenen_elements_desactivats(year):
    assert Supplier.objects.filter(active=False).count() == 1
    assert ExpenseCategory.objects.filter(active=False, name="Formació").exists()


def check_cap_compte_no_queda_mai_en_negatiu(year):
    """Ni el banc ni la caixa, al final de cap dia. El trànsit del proveïdor sí que hi pot quedar
    uns dies, quan es torna una targeta ja abonada: es compensa amb l'abonament següent."""
    signed = Case(
        When(direction=Movement.Direction.IN, then=F("amount_cents")), default=-F("amount_cents")
    )
    days = (
        Movement.objects.exclude(account__kind="transit")
        .values("account__name", "value_date")
        .annotate(total=Sum(signed)).order_by("account__name", "value_date")
    )  # fmt: skip
    balance, wrong = {}, []
    for row in days:
        name = row["account__name"]
        balance[name] = balance.get(name, 0) + row["total"]
        if balance[name] < 0:
            wrong.append((name, row["value_date"], balance[name]))
    assert not wrong, wrong[:10]
