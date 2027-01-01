"""Ajuts del conjunt «any» (docs/guies/dades-demo-any-diners.md, 13.4): una sol·licitud a cada
estat, amb requeriments, pròrroga, ingressos i paquets de justificació."""

from django.utils import timezone

from apps.core import demo_documents, demo_year
from apps.expenses.demo_year import A_DAY, PAID_AFTER, TREASURER
from apps.treasury.models import TreasuryAccount

from . import income, justification, package, requirements, services, tasks
from .models import GrantApplication, GrantCall

S = GrantApplication.Status
MASKED = {str(label): value for value, label in GrantCall.MaskedProofs.choices}


def plan(year):
    _calls, _applications, facts = demo_year.tables("13.4")
    for row in facts:
        year.at(row["Data"], "18:00", FACTS[row["Fet"]], year, row)
    for row in demo_year.table("13.3"):
        if row["Tipus"] == "Ajut":
            year.at(row["Data"], "11:00", receive, year, row)
    granted = {row["Codi"]: year.day(row["Data"]) for row in facts if row["Fet"] == "Concedit"}
    for row in demo_year.table("13.2"):
        if code := row["Ajut"]:
            day = max(granted[code], year.day(row["Data"]) + PAID_AFTER) + A_DAY
            year.at(day, "13:00", link, year, {"Codi": code, "Detall": row["Ordre"]})
    year.every_week(tasks.send_reminders)


def _by(year):
    return year.get("admin", TREASURER)


def _sheet(index, code) -> dict:
    return next(row for row in demo_year.tables("13.4")[index] if row["Codi"] == code)


def _cents(text):
    return demo_year.cents(text) if text else None


# --- Fins a la resolució -------------------------------------------------------------------------


def detect(year, row):
    by, code = _by(year), row["Codi"]
    sheet, request = _sheet(0, code), _sheet(1, code)
    source = request["Còpia de"] and year.get("grant", request["Còpia de"])
    call = services.copy_call(source.call, by=by) if source else GrantCall()
    call.body, call.name = sheet["Organisme"], sheet["Convocatòria"]
    call.edition_label, call.max_amount_cents = sheet["Edició"], _cents(sheet["Màxim"])
    call.eligibility_requirements = sheet["Requisits"]
    call.accepts_masked_proofs = MASKED[sheet["Còpies tapades"]]
    call.max_resolution_days = (
        int(sheet["Resposta en"].split()[0]) if sheet["Resposta en"] else None
    )
    for field, column in DATES.items():
        setattr(call, field, year.day(sheet[column]) if sheet[column] else None)
    names = request["Documents"].split("; ")
    call = services.save_call(call, documents=names, by=by)
    if source:
        application = services.copy_application(source, call, by=by)
    else:
        application = services.create_application(
            call, responsible=by.person, department=year.get("department", request["Departament"]),
            by=by, amount_requested_cents=_cents(request["Demanat"]),
        )  # fmt: skip
    year.put("grant", code, application)


DATES = {
    "opens_on": "Obre", "closes_on": "Tanca", "justification_due_on": "Justificació",
    "eligible_expenses_from": "Despeses des de", "eligible_expenses_to": "Despeses fins a",
}  # fmt: skip


def accept(year, row):
    application = year.get("grant", row["Codi"])
    services.review_eligibility(
        application.call, status="eligible", notes=row["Text"], by=_by(year)
    )
    services.transition(application, S.PREPARING, by=_by(year))


def refuse(year, row):
    """No elegible: l'app tanca la sol·licitud amb el mateix motiu."""
    call = year.get("grant", row["Codi"]).call
    services.review_eligibility(call, status="not_eligible", notes=row["Text"], by=_by(year))


def get_ready(year, row):
    count = int(row["Detall"]) if row["Detall"] else None
    for document in year.get("grant", row["Codi"]).documents.order_by("pk")[:count]:
        services.set_document_ready(document, ready=True, by=_by(year))


def submit(year, row):
    get_ready(year, row)
    services.transition(
        year.get("grant", row["Codi"]), S.SUBMITTED, by=_by(year),
        submitted_on=timezone.localdate(), submission_ref=f"PROVA-{row['Codi']}",
        amount_requested_cents=_cents(_sheet(1, row["Codi"])["Demanat"]),
    )  # fmt: skip


def _resolve(year, row, status, document, **data):
    services.resolve(
        year.get("grant", row["Codi"]), status, uploaded=demo_documents.upload(document),
        by=_by(year),
        resolved_on=timezone.localdate(), **data,
    )  # fmt: skip


def grant(year, row):
    _resolve(year, row, S.GRANTED, "ajut-resolucio", amount_granted_cents=_cents(row["Detall"]))


def deny(year, row):
    _resolve(
        year, row, S.DENIED, "ajut-resolucio-denegada", reason=row["Detall"],
        improvements=row["Text"],
    )  # fmt: skip


def close(year, row):
    services.transition(year.get("grant", row["Codi"]), S.CLOSED, reason=row["Text"], by=_by(year))


def undo(year, row):
    services.undo_last_transition(
        year.get("grant", row["Codi"]), reason=row["Text"], by=year.get("admin", "admin-demo")
    )


def hand_over(year, row):
    services.change_responsible(
        year.get("grant", row["Codi"]), year.get("admin", row["Detall"]).person, by=_by(year),
        note=row["Text"],
    )  # fmt: skip


# --- Un cop concedit ----------------------------------------------------------------------------


def receive(year, row):
    income.record_grant_income(
        year.get("grant", row["Concepte"].split(",")[0]),
        amount_cents=demo_year.cents(row["Import"]),
        account=TreasuryAccount.objects.get(name=row["Compte"]),
        value_date=timezone.localdate(),
        by=_by(year),
    )


def _open(application):
    """El requeriment de l'organisme que espera resposta, si n'hi ha."""
    return application.requirements.filter(origin="body", answered_on__isnull=True).first()


def link(year, row):
    """«055: 50,00 €», o només l'ordre per imputar-hi la despesa sencera."""
    order, _colon, cents = row["Detall"].partition(": ")
    application, expense = year.get("grant", row["Codi"]), year.get("expense", order)
    justification.link_expense(
        application, expense, _cents(cents) or expense.amount_cents, by=_by(year),
        requirement=_open(application),
    )  # fmt: skip


def unlink(year, row):
    links = year.get("grant", row["Codi"]).expense_links
    found = links.get(expense=year.get("expense", row["Detall"]), removed_at__isnull=True)
    justification.unlink_expense(found, by=_by(year))


def extend(year, row):
    requirements.set_justification_extension(
        year.get("grant", row["Codi"]), extended_to=year.day(row["Detall"]), reason=row["Text"],
        by=_by(year),
    )  # fmt: skip


def require(year, row):
    """El del club és el document que li falta: l'app no deixa presentar una sol·licitud amb un
    document sense fer, però sí obrir-se un requeriment per a la justificació."""
    description, _colon, reason = row["Text"].partition(": ")
    own = row["Fet"] == "Requeriment del club"
    requirements.record_requirement(
        year.get("grant", row["Codi"]), origin="club" if own else "body",
        origin_reason=reason[:1].upper() + reason[1:] if own else "",
        description=description if own else row["Text"], received_on=timezone.localdate(),
        due_on=year.day(row["Detall"]), responsible=_by(year).person, by=_by(year),
    )  # fmt: skip


def pack(year, row):
    application = year.get("grant", row["Codi"])
    return package.build_package(application, _by(year), _open(application))


def send(year, row):
    made, application = pack(year, row), year.get("grant", row["Codi"])
    package.submit_package_version(
        application, made, sent_on=timezone.localdate(), by=_by(year),
        requirement=_open(application),
    )  # fmt: skip


FACTS = {
    "Detectat": detect, "Elegible": accept, "No elegible": refuse, "Documents a punt": get_ready,
    "Presentat": submit, "Concedit": grant, "Denegat": deny, "Tancat": close, "Canvi desfet": undo,
    "Responsable": hand_over, "Enllaç": link, "Enllaç tret": unlink, "Pròrroga": extend,
    "Requeriment": require, "Requeriment del club": require, "Paquet": pack, "Paquet enviat": send,
}  # fmt: skip
