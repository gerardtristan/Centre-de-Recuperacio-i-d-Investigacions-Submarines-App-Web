"""Diners del 09 del conjunt «any» (docs/guies/dades-demo-any-diners.md, 13.1 a 13.3, 13.5 i 13.7):
proveïdors, despeses amb els documents, el pagament i el repartiment, altres ingressos i hores de
voluntariat. El cost de les llicències que el club paga a la federació (16.3) hi entra amb una
factura per mes."""

import datetime
import re

from django.utils import timezone

from apps.core import business_settings, demo_documents, demo_year
from apps.licences.models import Licence
from apps.licences.prices import applicable
from apps.margins.included_licence import CATEGORY_KEY
from apps.treasury.demo_year import months
from apps.treasury.models import TreasuryAccount

from . import allocation, catalogues, documents, income, services, volunteering
from .models import ExpenseAllocation, ExpenseCategory, OtherIncome, Supplier

TREASURER = "tresorer-demo"
PAID_AFTER, A_DAY = datetime.timedelta(days=5), datetime.timedelta(days=1)
Document = documents.Document
PROOF = "comprovant-transferencia"
FEDERATION = "Llicències de la federació"
INCOME_KINDS = {
    "Altres": OtherIncome.Kind.OTHER,
    "Patrocini": OtherIncome.Kind.SPONSORSHIP,
    "Donació": OtherIncome.Kind.DONATION,
}


def plan(year):
    year.at(demo_year.START, "09:00", open_books, year)
    for row in demo_year.tables("13.1")[1]:
        year.at(row["Data"], "09:30", change_list, year, row)
    for row in demo_year.table("13.2"):
        year.at(row["Data"], "12:00", record, year, row)
    for row in demo_year.table("13.3"):
        if row["Tipus"] != "Ajut":  # el registra l'apartat d'ajuts, amb la sol·licitud
            year.at(row["Data"], "11:00", receive, year, row)
    for row in demo_year.table("13.5"):
        year.at(row["Data"], demo_year.DEFAULT_TIME, volunteer, year, row)
    for row in demo_year.table("13.7"):
        if row["Què li passa"] in ACTIONS and row["Data"]:
            year.at(row["Data"], "17:00", ACTIONS[row["Què li passa"]], year, row)
    for first, last in months(year):
        year.at(last, "22:30", pay_federation, year, first, last)


def open_books(year):
    by = year.get("admin", TREASURER)
    for row in demo_year.table("13.1"):
        year.put(
            "supplier",
            row["Codi"],
            catalogues.create(Supplier, by=by, name=row["Nom"], tax_id=row["NIF"]),
        )
    # El document no li dona proveïdor ni categoria: el cost de les llicències només surt a 16.3.
    federation = catalogues.create(
        Supplier, by=by, name="Federació de busseig (prova)", tax_id="PROVA-NIF-10"
    )
    year.put("supplier", "FED", federation)
    catalogues.create(ExpenseCategory, by=by, name=FEDERATION)
    business_settings.change(CATEGORY_KEY, FEDERATION, by)


def change_list(year, row):
    model = Supplier if row["Llista"] == "Proveïdors" else ExpenseCategory
    by, name = year.get("admin", TREASURER), row["Element"]
    if row["Què li passa"] == "Nou":
        catalogues.create(model, by=by, name=name)
    else:
        catalogues.set_active(model.objects.get(name=name), False, by=by)


def _case(order, what) -> bool:
    """Si l'apartat 13.7 diu això d'aquesta despesa."""
    return any(
        row["Ordre"] == order and row["Què li passa"] == what for row in demo_year.table("13.7")
    )


def _without_code(text) -> str:
    """«Cens als Ullastres (S30)» sense el codi, que només és del document."""
    return re.sub(r" \([A-Z]\d\d\)", "", text)


def _fields(year, row) -> dict:
    return {
        "amount_cents": demo_year.cents(row["Import"]),
        "department": year.get("department", row["Departament"]),
    }


def record(year, row):
    by, code = year.get("admin", TREASURER), row["Ordre"]
    wrong = next(
        (r["Detall"].split(": ") for r in demo_year.table("13.7")
         if r["Ordre"] == code and r["Què li passa"] == "Corregida"), None,
    )  # fmt: skip
    expense = _expense(
        by,
        invoice="" if _case(code, "Sense factura") or _comes_later(row) else _invoice_of(row),
        supplier=year.get("supplier", row["Proveïdor"]),
        invoice_number=f"PROVA-{code}",
        category=ExpenseCategory.objects.get(name=row["Categoria"]),
        description=_without_code(row["Descripció"]),
        tax_cents=0 if row["IVA"] == "exempt" else demo_year.cents(row["IVA"]),
        **_fields(year, row | dict([wrong] if wrong else [])),
    )
    year.put("expense", code, expense)
    if row["Imputada a"]:
        activity = year.get("activity", row["Imputada a"])
        allocation.allocate(expense, [activity], ExpenseAllocation.Method.EQUAL, by=by)
    later = timezone.localdate() + PAID_AFTER
    if row["Estat"] == "Pagada":
        year.at(later, "12:00", pay, year, expense)
        if not _case(code, "Sense comprovant"):
            year.at(later + A_DAY, "12:30", prove, year, expense, _case(code, TO_REVIEW))
    elif row["Estat"] == "Anul·lada":
        year.at(later, "12:00", services.annul, expense, reason="Factura duplicada", by=by)


def _invoice_of(row) -> str:
    return demo_documents.matching(row["Proveïdor"])[0]


def _comes_later(row) -> bool:
    """La factura arriba un altre dia, i no perquè la primera fos il·legible."""
    return _case(row["Ordre"], "Arriba la factura") and not _case(
        row["Ordre"], "Factura il·legible"
    )


def _expense(by, *, invoice, **fields):
    expense = services.record_expense(by=by, invoice_date=timezone.localdate(), **fields)
    if invoice:
        _attach(by, expense, Document.INVOICE, invoice)
    return expense


def _attach(by, expense, document, name, *, reviewed=True):
    """Un document de la taula 18, d'una empresa: no cal tapar-hi cap compte."""
    documents.attach(expense, document, demo_documents.upload(name), by=by)
    if reviewed:
        documents.set_masking_not_needed(expense, document, by=by)


def pay(year, expense):
    bank = TreasuryAccount.objects.get(kind=TreasuryAccount.Kind.BANK)
    by = year.get("admin", TREASURER)
    services.pay(expense, account=bank, value_date=timezone.localdate(), by=by)


def prove(year, expense, to_review=False):
    _attach(
        year.get("admin", TREASURER), expense, Document.PAYMENT_PROOF, PROOF,
        reviewed=not to_review,
    )  # fmt: skip


# --- Documents, correccions i repartiments (13.7) ------------------------------------------------


def correct(year, row):
    services.update_expense(
        year.get("expense", row["Ordre"]), by=year.get("admin", TREASURER),
        **_fields(year, _final(row)),
    )  # fmt: skip


def _final(row):
    return next(r for r in demo_year.table("13.2") if r["Ordre"] == row["Ordre"])


def bring_invoice(year, row):
    expense, by = year.get("expense", row["Ordre"]), year.get("admin", TREASURER)
    _attach(by, expense, Document.INVOICE, _invoice_of(_final(row)))


def mask_proof(year, row):
    """La còpia amb el compte tapat; l'original ja hi és des de l'endemà del pagament."""
    expense, by = year.get("expense", row["Ordre"]), year.get("admin", TREASURER)
    documents.set_masking_not_needed(expense, Document.PAYMENT_PROOF, value=False, by=by)
    documents.attach_masked_copy(
        expense, Document.PAYMENT_PROOF, demo_documents.upload(PROOF), by=by
    )


def mark_illegible(year, row):
    document = Document.INVOICE if "Factura" in row["Què li passa"] else Document.PAYMENT_PROOF
    documents.mark_illegible(
        year.get("expense", row["Ordre"]), document, reason=row["Detall"],
        by=year.get("admin", TREASURER),
    )  # fmt: skip


def share(year, row):
    """«S17; S19», o «S30: 30,00 €; S34: 16,00 €» quan es reparteix a mà."""
    parts = [part.partition(": ") for part in row["Detall"].split("; ")]
    amounts = {year.get("activity", code): cents and demo_year.cents(cents)
               for code, _colon, cents in parts}  # fmt: skip
    allocation.allocate(
        year.get("expense", row["Ordre"]), list(amounts), METHODS[row["Què li passa"]],
        by=year.get("admin", TREASURER), amounts=amounts,
    )  # fmt: skip


TO_REVIEW = "Comprovant per mirar"  # ningú no ha dit encara si cal tapar-hi cap compte
METHODS = {
    "Repartida a mà": ExpenseAllocation.Method.MANUAL,
    "Repartida a parts iguals": ExpenseAllocation.Method.EQUAL,
    "Repartida per participants": ExpenseAllocation.Method.PARTICIPANTS,
}
ACTIONS = {
    "Corregida": correct, "Arriba la factura": bring_invoice, "Factura il·legible": mark_illegible,
    "Comprovant il·legible": mark_illegible, "Comprovant amb còpia tapada": mask_proof,
    **dict.fromkeys(METHODS, share),
}  # fmt: skip


# --- Ingressos, hores i federació ----------------------------------------------------------------


def receive(year, row):
    income.record_other_income(
        kind=INCOME_KINDS[row["Tipus"]],
        payer=row["Concepte"],
        amount_cents=demo_year.cents(row["Import"]),
        account=TreasuryAccount.objects.get(name=row["Compte"]),
        value_date=timezone.localdate(),
        department=year.get("department", row["Departament"]),
        activity=row["Activitat"] and year.get("activity", row["Activitat"]) or None,
        by=year.get("admin", TREASURER),
    )


def volunteer(year, row):
    volunteering.record_volunteer_hours(
        date=timezone.localdate(),
        hours=row["Hores"],
        role_label=row["Funció"],
        description=_without_code(row["Descripció"]),
        department=year.get("department", row["Departament"]),
        by=year.get("admin", TREASURER),
    )


def pay_federation(year, first, last):
    """Les llicències tramitades aquell mes, a preu de cost. Les incloses als cursos no hi són
    (16.3): són sense preu."""
    licences = Licence.objects.filter(
        filed_at__date__range=(first, last), price_cents__gt=0
    ).select_related("licence_type")
    costs = [applicable(row.licence_type, row.starts_on).federation_cost_cents for row in licences]
    if not costs:
        return
    by = year.get("admin", TREASURER)
    expense = _expense(
        by,
        invoice="comprovant-llicencia",
        supplier=year.get("supplier", "FED"),
        invoice_number=f"PROVA-FED-{first:%Y-%m}",
        category=ExpenseCategory.objects.get(name=FEDERATION),
        description=f"Llicències tramitades el mes {first:%m/%Y}: {len(costs)}",
        amount_cents=sum(costs),
        tax_cents=0,
        department=year.get("department", "General"),
        cost_centre=year.get("cost_centre", "General/Llicències"),
    )
    pay(year, expense)
    prove(year, expense)
