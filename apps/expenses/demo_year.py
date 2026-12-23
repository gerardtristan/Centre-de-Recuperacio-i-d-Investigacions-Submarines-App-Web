"""Diners del 09 del conjunt «any» (docs/guies/dades-demo-any.md, 13.1 a 13.3 i 13.5): proveïdors,
despeses amb factura, pagament i repartiment, altres ingressos i hores de voluntariat. El cost de
les llicències que el club paga a la federació (16.3) hi entra amb una factura per mes."""

import datetime
from functools import cache

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.core import business_settings, demo_year
from apps.licences.models import Licence
from apps.licences.prices import applicable
from apps.margins.included_licence import CATEGORY_KEY
from apps.treasury.demo_year import months
from apps.treasury.models import TreasuryAccount

from . import allocation, catalogues, documents, income, services, volunteering
from .models import ExpenseAllocation, ExpenseCategory, OtherIncome, Supplier

TREASURER = "tresorer-demo"
PAID_AFTER = datetime.timedelta(days=5)
FEDERATION = "Llicències de la federació"
INCOME_KINDS = {
    "Altres": OtherIncome.Kind.OTHER,
    "Patrocini": OtherIncome.Kind.SPONSORSHIP,
    "Donació": OtherIncome.Kind.DONATION,
}


def plan(year):
    year.at(demo_year.START, "09:00", open_books, year)
    for row in demo_year.table("13.2"):
        year.at(row["Data"], "12:00", record, year, row)
    for row in demo_year.table("13.3"):
        if row["Tipus"] != "Ajut":  # el registra l'apartat d'ajuts, amb la sol·licitud
            year.at(row["Data"], "11:00", receive, year, row)
    for row in demo_year.table("13.5"):
        year.at(row["Data"], demo_year.DEFAULT_TIME, volunteer, year, row)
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


def record(year, row):
    by, code = year.get("admin", TREASURER), row["Ordre"]
    expense = _expense(
        by,
        supplier=year.get("supplier", row["Proveïdor"]),
        invoice_number=f"PROVA-{code}",
        category=ExpenseCategory.objects.get(name=row["Categoria"]),
        description=row["Descripció"],
        amount_cents=demo_year.cents(row["Import"]),
        tax_cents=0 if row["IVA"] == "exempt" else demo_year.cents(row["IVA"]),
        department=year.get("department", row["Departament"]),
    )
    year.put("expense", code, expense)
    if row["Imputada a"]:
        activity = year.get("activity", row["Imputada a"])
        allocation.allocate(expense, [activity], ExpenseAllocation.Method.EQUAL, by=by)
    later = timezone.localdate() + PAID_AFTER
    if row["Estat"] == "Pagada":
        year.at(later, "12:00", pay, year, expense)
    elif row["Estat"] == "Anul·lada":
        year.at(later, "12:00", services.annul, expense, reason="Factura duplicada", by=by)


def _expense(by, **fields):
    """Una despesa d'avui amb la factura adjunta: és d'una empresa, no cal emmascarar-la."""
    expense = services.record_expense(by=by, invoice_date=timezone.localdate(), **fields)
    documents.attach(expense, "invoice", sample_document(), by=by)
    return documents.set_masking_not_needed(expense, "invoice", by=by)


def pay(year, expense):
    bank = TreasuryAccount.objects.get(kind=TreasuryAccount.Kind.BANK)
    by = year.get("admin", TREASURER)
    services.pay(expense, account=bank, value_date=timezone.localdate(), by=by)


def receive(year, row):
    income.record_other_income(
        kind=INCOME_KINDS[row["Tipus"]],
        payer=row["Concepte"],
        amount_cents=demo_year.cents(row["Import"]),
        account=TreasuryAccount.objects.get(name=row["Compte"]),
        value_date=timezone.localdate(),
        department=year.get("department", row["Departament"]),
        by=year.get("admin", TREASURER),
    )


def volunteer(year, row):
    volunteering.record_volunteer_hours(
        date=timezone.localdate(),
        hours=row["Hores"],
        role_label=row["Funció"],
        description=row["Descripció"],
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


# --- L'únic document -----------------------------------------------------------------------------


@cache
def _pdf() -> bytes:
    """Un PDF d'una pàgina, fet a mà: el mateix per a totes les factures i resolucions."""
    text = b"BT /F1 24 Tf 72 720 Td (Document de prova) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(text), text),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    content, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(content))
        content += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    table = b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    return content + (
        b"xref\n0 6\n0000000000 65535 f \n%strailer\n<< /Size 6 /Root 1 0 R >>\n"
        b"startxref\n%d\n%%%%EOF\n" % (table, len(content))
    )


def sample_document() -> SimpleUploadedFile:
    return SimpleUploadedFile("document-de-prova.pdf", _pdf(), content_type="application/pdf")
