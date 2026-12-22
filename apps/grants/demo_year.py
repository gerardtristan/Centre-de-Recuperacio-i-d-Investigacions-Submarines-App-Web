"""Ajuts del conjunt «any» (docs/guies/dades-demo-any.md, 13.4): un de concedit i per justificar
(J1), un en preparació (J2), un de denegat (J3) i un de detectat (J4)."""

import datetime

from django.utils import timezone

from apps.core import demo_year
from apps.expenses.demo_year import PAID_AFTER, TREASURER, sample_document
from apps.treasury.models import TreasuryAccount

from . import income, justification, requirements, services, tasks
from .models import GrantApplication, GrantCall

S = GrantApplication.Status
FOUNDATION, ENVIRONMENT = "Fundació Mar Obert (prova)", "Biologia i Medi Ambient"
GRANTED_ON = "25/05/2026"
# El que l'apartat 13.4 diu en prosa: convocatòria, departament, import demanat i documents.
GRANTS = {
    "J1": {
        "body": FOUNDATION, "name": "Ciència ciutadana al litoral 2026",
        "opens_on": "15/01/2026", "closes_on": "28/02/2026",
        "eligible_expenses_from": "01/03/2026", "eligible_expenses_to": "31/12/2026",
        "justification_due_on": "28/02/2027",
        "department": ENVIRONMENT, "amount": 300_000, "documents": ["Memòria", "Pressupost"],
    },
    "J2": {
        "body": "Ajuntament de prova", "name": "Neteges de platja 2027",
        "closes_on": "D+25", "department": ENVIRONMENT, "amount": 120_000,
        "documents": ["Memòria", "Pressupost", "Estatuts del club", "Certificat bancari"],
    },
    "J3": {
        "body": FOUNDATION, "name": "Patrimoni marítim 2025",
        "closes_on": "30/09/2025", "department": "Història", "amount": 150_000,
        "documents": ["Memòria", "Pressupost"],
    },
    "J4": {
        "body": "Ens de l'esport (prova)", "name": "Material esportiu 2027",
        "opens_on": "D+30", "department": "Material", "amount": None, "documents": [],
    },
}  # fmt: skip


def plan(year):
    for code, detected, prepared in (
        ("J3", "08/09/2025", "10/09/2025"), ("J1", "26/01/2026", "02/02/2026"),
        ("J2", "D−21", "D−14"), ("J4", "D−6", None),
    ):  # fmt: skip
        year.at(detected, demo_year.DEFAULT_TIME, detect, year, code)
        if prepared:
            year.at(prepared, demo_year.DEFAULT_TIME, prepare, year, code)
    year.at("D−7", demo_year.DEFAULT_TIME, get_ready, year, "J2", 2)
    year.at("30/09/2025", demo_year.DEFAULT_TIME, submit, year, "J3")
    year.at("20/02/2026", demo_year.DEFAULT_TIME, submit, year, "J1")
    year.at(
        "15/12/2025", demo_year.DEFAULT_TIME, resolve, year, "J3", S.DENIED,
        reason="El pressupost de la convocatòria s'ha exhaurit.",
        improvements="Concretar quines peces es restauren i amb quin calendari.",
    )  # fmt: skip
    year.at(
        GRANTED_ON, demo_year.DEFAULT_TIME, resolve, year, "J1", S.GRANTED,
        amount_granted_cents=250_000,
    )  # fmt: skip
    for row in demo_year.table("13.3"):
        if row["Tipus"] == "Ajut":
            year.at(row["Data"], "11:00", receive, year, row)
    granted = year.day(GRANTED_ON) + datetime.timedelta(days=1)
    for row in demo_year.table("13.2"):
        if row["Ajut"]:
            day = max(granted, year.day(row["Data"]) + PAID_AFTER)
            year.at(day, "13:00", link, year, row["Ajut"], row["Ordre"])
    year.at("10/06/2026", "12:00", ask_for_certificate, year)
    year.every_week(tasks.send_reminders)


def detect(year, code):
    data, by = dict(GRANTS[code]), year.get("admin", TREASURER)
    department, amount = year.get("department", data.pop("department")), data.pop("amount")
    names = data.pop("documents")
    call = services.save_call(
        GrantCall(**{k: year.day(v) if k.endswith(("_on", "_from", "_to")) else v
                     for k, v in data.items()}),
        documents=names, by=by,
    )  # fmt: skip
    application = services.create_application(
        call, responsible=by.person, department=department, by=by, amount_requested_cents=amount
    )
    year.put("grant", code, application)


def prepare(year, code):
    application, by = year.get("grant", code), year.get("admin", TREASURER)
    services.review_eligibility(
        application.call, status="eligible", by=by,
        notes="El club és una entitat sense ànim de lucre i compleix les bases.",
    )  # fmt: skip
    services.transition(application, S.PREPARING, by=by)


def get_ready(year, code, count=None):
    documents = year.get("grant", code).documents.order_by("pk")[:count]
    for document in documents:
        services.set_document_ready(document, ready=True, by=year.get("admin", TREASURER))


def submit(year, code):
    get_ready(year, code)
    services.transition(
        year.get("grant", code), S.SUBMITTED, by=year.get("admin", TREASURER),
        submitted_on=timezone.localdate(), submission_ref=f"PROVA-{code}",
        amount_requested_cents=GRANTS[code]["amount"],
    )  # fmt: skip


def resolve(year, code, status, **data):
    services.resolve(
        year.get("grant", code), status, uploaded=sample_document(),
        by=year.get("admin", TREASURER), resolved_on=timezone.localdate(), **data,
    )  # fmt: skip


def receive(year, row):
    income.record_grant_income(
        year.get("grant", "J1"),
        amount_cents=demo_year.cents(row["Import"]),
        account=TreasuryAccount.objects.get(name=row["Compte"]),
        value_date=timezone.localdate(),
        by=year.get("admin", TREASURER),
    )


def link(year, code, order):
    expense = year.get("expense", order)
    justification.link_expense(
        year.get("grant", code), expense, expense.amount_cents, by=year.get("admin", TREASURER)
    )


def ask_for_certificate(year):
    """El document pendent de J1. L'app no deixa presentar una sol·licitud amb un document sense
    fer: aquí és un requeriment que obre el club per a la justificació."""
    by = year.get("admin", TREASURER)
    requirements.record_requirement(
        year.get("grant", "J1"), origin="club", origin_reason="El demana la justificació.",
        received_on=timezone.localdate(), description="Certificat bancari",
        due_on=year.day(GRANTS["J1"]["justification_due_on"]), responsible=by.person, by=by,
    )  # fmt: skip
