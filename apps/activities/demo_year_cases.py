"""Casos del conjunt «any»: un per a cada estat principal d'inscripcions, baixes, devolucions,
reforços, titulacions, instructors i medi ambient (docs/guies/dades-demo-any-activitats.md, 3.9,
8.3, 8.8, 9.2, 9.3 i 10.9 a 10.13)."""

import datetime
import re
import unicodedata
from collections import defaultdict
from functools import partial

from django.utils import timezone

from apps.accounts.models import Account
from apps.core import club_calendar, demo_year
from apps.core.models import ClubDay
from apps.payments.demo_year import pay

from . import (
    attendance,
    availability,
    cancellation,
    catalogue,
    certification_records,
    comments,
    deadlines,
    demo_year_files,
    filings,
    guardians,
    guests,
    leave_requests,
    member_cancellation,
    notifications,
    reassign,
    reinforcement,
    requirement_acceptance,
    saved,
    services,
    waitlist,
)
from . import enrolment as enrolments
from .demo_year import course_sessions, instructors
from .models import (
    CertificationAgency,
    DiverCertification,
    Enrolment,
    LeaveRequest,
    RefundProposal,
    RequirementsMode,
    Session,
)

DAY = datetime.timedelta(days=1)
MANAGER = "cursos-demo"


def plan(year):
    year.at(demo_year.START, "08:50", mark_club_days, year)
    for row in demo_year.tables("3.3")[1]:
        year.at(row["Introduït"], "17:00", change_place_price, year, row)
    for row in demo_year.table("8.3"):
        plan_declaration(year, row)
    for row in demo_year.table("8.1"):
        if found := re.search(r"enviada a la federació el (\S+)\)", row["Nota"]):
            year.at(found[1], "11:00", send_homologation, year, row["Núm."])
    for row in demo_year.table("8.8"):
        year.at(row["Demanada"], "18:00", bring_homologation, year, row)
        year.at(row["Enviada"], "12:00", send_homologation, year, row["Núm."])
        year.at(row["Tancada"], "13:00", close_homologation, year, row)
    for row in demo_year.table("9.2"):
        plan_reinforcement(year, row)
    for row in demo_year.tables("9.3")[1]:
        year.at("D−11", "21:00", say_availability, year, row)
    for row in demo_year.tables("9.3")[2]:
        if year.day(row["Canviat el"]) <= year.today:
            year.at(row["Canviat el"], "09:30", change_teacher, year, row)
    for row in demo_year.table("10.10"):
        year.at(row["Dia"], row["Hora"], ENROLMENT_FACTS[row["Què passa"]], year, row)
    for row in demo_year.table("10.11"):
        year.at(row["Dia"], "17:30", enrol_newcomer, year, row)
    for row in demo_year.table("10.12"):
        year.at(row["Dia"], row["Hora"], send_message, year, row)
    for ref, row in enumerate(demo_year.table("10.13")):
        year.at(row["Dia"], row["Hora"], comment, year, row, ref)
        if row["Retirat"]:
            year.at(row["Retirat"], "20:00", withdraw_comment, year, row, ref)
    plan_reminders(year)
    demo_year_files.plan(year)


def manager(year):
    return year.get("admin", MANAGER)


# --- Calendari i llocs (3.9 i 3.3) ------------------------------------------------------------


def mark_club_days(year):
    kinds = {"Festiu": ClubDay.Kind.HOLIDAY, "Tancat": ClubDay.Kind.CLOSED}
    groups = defaultdict(list)
    for row in demo_year.table("3.9"):
        groups[kinds[row["Mena"]], row["Cada any"] == "Sí"].append(
            (year.day(row["Dia"]), row["Nom"])
        )
    for (kind, yearly), rows in groups.items():
        club_calendar.add(rows, kind=kind, yearly=yearly, by=year.get("admin", "admin-demo"))


def change_place_price(year, row):
    price = demo_year.cents(row["Preu"])
    catalogue.change_place_price(
        year.get("place", row["Lloc"]), by=manager(year), price_member_cents=price,
        price_non_member_cents=price, valid_from=year.day(row["Vigent des de"]),
        note="Preu acordat amb el centre per a la temporada.",
    )  # fmt: skip


# --- Titulacions declarades (8.3) -------------------------------------------------------------


def plan_declaration(year, row):
    code, outcome = row["Núm."], row["Com queda"]
    ref = f"{code}/{row['Nivell']}"
    year.at(row["Dia"], "20:00", declare, year, row, ref)
    if outcome.startswith("Verificada"):
        year.at(outcome, "11:00", verify, year, ref)
    elif outcome.startswith("Rebutjada"):
        year.at(outcome, "11:00", reject_declaration, year, ref, row["Motiu o nota"])
    elif outcome.startswith("La retira"):
        year.at(outcome, "19:30", withdraw, year, code, ref)
    pattern = r"Homologació demanada l'(\S+) i rebutjada el (\S+): «(.+?)»"
    if found := re.search(pattern, row["Motiu o nota"]):
        year.at(found[1], "20:00", ask_homologation, year, code, ref)
        year.at(found[2], "11:00", reject_homologation, year, ref, found[3])


def declare(year, row, ref):
    agency = CertificationAgency.objects.get(name=row["Agència"])
    row = certification_records.declare(
        year.get("person", row["Núm."]), by=year.get("account", row["Núm."]),
        level=year.get("level", row["Nivell"]), agency=agency, year=int(row["Any"]),
    )  # fmt: skip
    year.put("declared", ref, row)


def verify(year, ref):
    certification_records.verify(year.get("declared", ref), by=year.get("admin", "secretaria-demo"))


def reject_declaration(year, ref, reason):
    certification_records.reject(
        year.get("declared", ref), by=year.get("admin", "secretaria-demo"), reason=reason
    )


def withdraw(year, code, ref):
    certification_records.withdraw(year.get("declared", ref), by=year.get("account", code))


def ask_homologation(year, code, ref):
    filing = filings.request_homologation(year.get("declared", ref), by=year.get("account", code))
    year.put("declared_filing", ref, filing)


def send_homologation(year, code):
    filings.mark_filed(year.get("homologation", code), by=year.get("admin", "secretaria-demo"))


def reject_homologation(year, ref, reason):
    by, filing = year.get("admin", "secretaria-demo"), year.get("declared_filing", ref)
    filings.reject(filings.mark_filed(filing, by=by), by=by, reason=reason)


def bring_homologation(year, row):
    """La d'un no soci (8.8): la secretaria carrega el títol i la demana per ell."""
    by = year.get("admin", "secretaria-demo")
    origin = certification_records.load(
        year.get("person", row["Núm."]), by=by, source=DiverCertification.Source.DECLARED,
        level=year.get("level", row["Nivell"]), issued_on=datetime.date(int(row["Any"]), 1, 1),
    )  # fmt: skip
    year.put("homologation", row["Núm."], filings.request_homologation(origin, by=by))


def close_homologation(year, row):
    by, code = year.get("admin", "secretaria-demo"), row["Núm."]
    filing, outcome = year.get("homologation", code), row["Com queda"]
    if outcome.startswith("Rebutjada"):
        filings.reject(filing, by=by, reason=re.search("«(.+)»", outcome)[1])
        return
    filings.mark_done(
        filing, by=by, target_level=year.get("level", outcome),
        number=f"PROVA-T-{code}", issued_on=year.day(row["Tancada"]),
    )  # fmt: skip


# --- Reforços i instructors (9.2 i 9.3) -------------------------------------------------------


def plan_reinforcement(year, row):
    login = instructors()[
        next(r["Instructor"] for r in demo_year.table("9") if r["Codi"] == row["Curs"])
    ]
    year.at(row["Proposat el"], "20:00", propose_reinforcement, year, row, login)
    year.at(row["Respost el"], "18:00", answer_reinforcement, year, row, login)
    if row["Resposta"] == "Confirmat":
        day, hours, _place = row["Classe o motiu"].split(", ")
        year.at(day, hours.split("-")[1], hold_reinforcement, year, row, login)


def propose_reinforcement(year, row, login):
    ref = f"{row['Curs']}/{row['Alumne']}"
    proposal = reinforcement.propose(
        year.get("enrolment", ref), by=year.get("admin", login), classes=int(row["Classes"]),
        reason=row["Per què"],
    )  # fmt: skip
    year.put("reinforcement", ref, proposal)


def answer_reinforcement(year, row, login):
    proposal = year.get("reinforcement", f"{row['Curs']}/{row['Alumne']}")
    if row["Resposta"] == "Rebutjat":
        reinforcement.reject(proposal, by=manager(year), reason=row["Classe o motiu"])
        return
    day, hours, place = row["Classe o motiu"].split(", ")
    start, end = (year._moment(year.day(day), hour) for hour in hours.split("-"))
    data = {
        "kind": Session.Kind.POOL, "starts_at": start, "ends_at": end,
        "place": year.get("place", place), "instructors": [year.get("admin", login).person],
    }  # fmt: skip
    reinforcement.confirm(proposal, by=manager(year), sessions_data=[data])


def hold_reinforcement(year, row, login):
    enrolment = year.get("enrolment", f"{row['Curs']}/{row['Alumne']}")
    session = Session.objects.get(reinforcement_for=enrolment)
    attendance.mark(enrolment, session, present=True, by=year.get("admin", login))


def say_availability(year, row):
    by = year.get("admin", instructors()[row["Instructor"]])
    hours = [datetime.time.fromisoformat(h) for h in row["Hores"].split("-") if h] or [None, None]
    availability.add(
        by.person, by=by, can=row["Pot"] == "Sí", starts_on=year.day(row["Del"]),
        ends_on=year.day(row["Fins al"]) if row["Fins al"] else None,
        weekly=row["Cada setmana"] == "Sí", starts_at=hours[0], ends_at=hours[1],
    )  # fmt: skip


def change_teacher(year, row):
    absent, substitute = (
        year.get("admin", instructors()[row[name]]).person for name in ("Hi havia", "La dona")
    )
    day = year.day(row["Dia"])
    choices = {
        session.pk: (reassign.version(session), [substitute.pk])
        for session in Session.objects.filter(
            activity=year.get("activity", row["Curs"]), starts_at__date=day
        )
    }
    reassign.confirm(choices, absent=absent, by=manager(year))


# --- Inscripcions (10.10 i 10.11) -------------------------------------------------------------


def _of(year, row):
    return year.get("enrolment", f"{row['Codi']}/{row['Qui']}")


def _account(year, row):
    return year.get("person", row["Qui"]).accounts.get(kind=Account.Kind.PERSONAL)


def enrol(year, row, *, authorised=True):
    """Com `demo_year.enrol`; sense autorització, la d'un menor queda per registrar."""
    person, account = year.get("person", row["Qui"]), _account(year, row)
    enrolment = enrolments.enrol(
        year.get("activity", row["Codi"]), person, channel=Enrolment.Channel.ACCOUNT, actor=account
    )
    if authorised and guardians.unauthorised(enrolment):
        guardians.authorise(enrolment, by=manager(year))
    year.put("enrolment", f"{row['Codi']}/{row['Qui']}", enrolment)
    if row["Detall"]:
        pay(year, enrolment.charge, row["Detall"])


def authorise(year, row):
    guardians.authorise(_of(year, row), by=manager(year))


def undo_authorisation(year, row):
    guardians.undo(_of(year, row), by=manager(year), reason=row["Detall"])


def cancel_own(year, row):
    member_cancellation.cancel(_of(year, row), by=_account(year, row), reason=row["Detall"])


def request_leave(year, row):
    enrolment = _of(year, row)
    if enrolment.activity.ends_on < timezone.localdate():
        return  # la càrrega es fa quan el curs en marxa ja ha acabat
    member_cancellation.request_leave(enrolment, by=_account(year, row), reason=row["Detall"])


def answer_leave(year, row, *, accept):
    leave = LeaveRequest.objects.get(enrolment=_of(year, row), status=LeaveRequest.Status.PENDING)
    leave_requests.decide(leave, accept=accept, reason=row["Detall"], by=manager(year))


def cancel_by_club(year, row):
    cancellation.cancel_enrolment(_of(year, row), by=manager(year), reason=row["Detall"])


def decide_refund(year, row, *, approve):
    proposal = RefundProposal.objects.get(
        enrolment=_of(year, row), status=RefundProposal.Status.PROPOSED
    )
    cancellation.decide_refund(
        proposal, approve=approve, note=row["Detall"], by=year.get("admin", "tresorer-demo")
    )


def accept_place(year, row):
    enrolment = deadlines.accept_offer(_of(year, row), actor=_account(year, row))
    if row["Detall"]:
        pay(year, enrolment.charge, row["Detall"])


def decline_place(year, row):
    deadlines.decline_offer(_of(year, row), actor=_account(year, row))


def move_up(year, row):
    position, reason = row["Detall"].split(": ", 1)
    waitlist.move(_of(year, row), int(position), by=manager(year), reason=reason)


def accept_requirements(year, row):
    requirement_acceptance.accept(_of(year, row), by=manager(year), reason=row["Detall"])


def block_on_requirements(year, row):
    """Sense llicència vigent no s'hi pot inscriure ningú: la resta només ho avisen."""
    services.update_activity(
        year.get("activity", row["Codi"]), by=manager(year),
        requirements_mode=RequirementsMode.BLOCK,
    )  # fmt: skip


def save_activity(year, row):
    saved.save(year.get("person", row["Qui"]), year.get("activity", row["Codi"]).pk)


ENROLMENT_FACTS = {
    "S'inscriu": enrol,
    "S'inscriu sense autorització": partial(enrol, authorised=False),
    "Arriba l'autorització": authorise,
    "Es desfà l'autorització": undo_authorisation,
    "S'accepta el que li falta": accept_requirements,
    "Els requisits bloquegen": block_on_requirements,
    "S'esborra": cancel_own,
    "Demana la baixa": request_leave,
    "Se li accepta la baixa": partial(answer_leave, accept=True),
    "No se li accepta la baixa": partial(answer_leave, accept=False),
    "El club l'esborra": cancel_by_club,
    "Devolució feta": partial(decide_refund, approve=True),
    "Devolució no feta": partial(decide_refund, approve=False),
    "Accepta la plaça": accept_place,
    "No vol la plaça": decline_place,
    "Puja a la llista": move_up,
    "Passen els terminis": lambda _year, _row: deadlines.run_deadlines(),
    "Guarda l'activitat": save_activity,
}


def enrol_newcomer(year, row):
    first, *last = row["Nom i cognoms"].split()
    data = {
        "first_name": first, "last_name": " ".join(last),
        "birth_date": year.day(row["Naixement"]),
        "privacy_signed_on": year.day(row["Dia"]),
    }  # fmt: skip
    if row["Representant"]:
        name, phone = row["Representant"].split(", ")
        data |= {"guardian_name": name, "guardian_phone": _phone(phone),
                 "guardian_email": _email(name), "guardian_authorised": True}  # fmt: skip
    else:
        data |= {"contact_email": _email(row["Nom i cognoms"]), "phone": _phone(row["Telèfon"])}
    enrolment = guests.enrol_guest(year.get("activity", row["Codi"]), data, by=manager(year))
    year.put("enrolment", f"{row['Codi']}/{row['Nom i cognoms']}", enrolment)
    if row["Paga"]:
        pay(year, enrolment.charge, row["Paga"])


def _phone(extension):
    return f"+34600000{extension}"


def _email(name):
    plain = unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode()
    first, last, *_rest = plain.split()
    return f"{first}.{last}@example.org"


# --- Missatges, recordatoris i comentaris (10.12 i 10.13) -------------------------------------


def send_message(year, row):
    notifications.send_message(
        year.get("activity", row["Codi"]), by=manager(year), subject=row["Assumpte"],
        body=row["Text"],
    )  # fmt: skip


def plan_reminders(year):
    """La tasca diària, només els dies que hi ha algú a qui recordar alguna cosa."""
    days = {year.day(row["Dia"]) for row in demo_year.table("10.1")}
    for row in demo_year.table("9"):
        days |= {day for day, *_rest in course_sessions(row["Codi"])}
    for day in sorted(days):
        if demo_year.START <= day - 2 * DAY <= year.today:
            year.at(day - 2 * DAY, "08:00", lambda: notifications.send_reminders())


def comment(year, row, ref):
    row = comments.publish(
        year.get("activity", row["Codi"]), by=year.get("admin", row["Qui"]), text=row["Comentari"],
        uploads=[demo_year_files.upload(name) for name in row["Fitxers"].split("; ") if name],
    )  # fmt: skip
    year.put("comment", ref, row)


def withdraw_comment(year, row, ref):
    comments.withdraw(
        year.get("comment", ref), by=year.get("admin", row["Qui"]),
        reason=row["Retirat"].split(": ", 1)[1],
    )  # fmt: skip
