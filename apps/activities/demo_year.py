"""Catàlegs i cursos del conjunt «any» (docs/guies/dades-demo-any.md, 3.2, 3.3, 3.6 i 9)."""

import datetime
import re
from functools import cache, partial

from apps.accounts.models import Account
from apps.core import business_settings, demo_year
from apps.payments.demo_year import pay

from . import (
    assessment,
    attendance,
    catalogue,
    certificates,
    filings,
    guardians,
    reinforcement,
    services,
    sessions,
    states,
)
from . import enrolment as enrolments
from .models import (
    CertificationFiling,
    CourseOutcome,
    Enrolment,
    EnvironmentalSubtype,
    Incident,
    OutingType,
    Session,
)

ENVIRONMENT = "Biologia i Medi Ambient"
KINDS = {
    "Teoria": Session.Kind.THEORY, "Piscina": Session.Kind.POOL, "Mar": Session.Kind.SEA,
}  # fmt: skip
# Oberts a no socis sense cap preu de no soci a la taula: G01 i G09 s'hi inscriuen (9 i 11).
OPEN_ENTRIES = {"B1E", "BATEIG"}
FILED_AFTER, FILING_DONE_AFTER = map(datetime.timedelta, (7, 15))  # 9.1

# El que l'apartat 9.1 diu en prosa. La resta de sessions: present i «Assolit».
ACHIEVED, NOT_ACHIEVED, NEEDS = "achieved", "not_achieved", "needs_reinforcement"
ABSENT = {
    "C01/143": {"28/10/2025", "06/11/2025", "15/11/2025"},
    "C03/124": {"29/01/2026"},
    "C04/151": {"25/04/2026", "07/05/2026", "16/05/2026"},
    "C09/142": {"20/10/2026"},
    "C12/125": {"03/12/2026"},
}
BUOYANCY = "Control de la flotabilitat"
ASSESSED = {
    "C01/143": {"29/11/2025": (NOT_ACHIEVED, ""), "30/11/2025": (NOT_ACHIEVED, "")},
    "C04/151": {"21/06/2026": (NOT_ACHIEVED, "")},
    "C04/152": {"09/05/2026": (NEEDS, "Buidat de màscara")},
    "C09/142": {"21/11/2026": (NEEDS, BUOYANCY), "22/11/2026": (NEEDS, BUOYANCY)},
}
FAILED = {
    "C01/143": "No assoleix les dues últimes pràctiques de mar.",
    "C04/151": "No assoleix l'última pràctica de mar.",
    "C09/142": "Pendent de reforç: control de la flotabilitat.",
}
REINFORCED = "C09/142"
INCIDENTS = {
    ("C04", "06/06/2026"): (Incident.Kind.BOAT, "Sortida amb 40 minuts de retard"),
    ("C09", "14/11/2026"): (Incident.Kind.WEATHER, "Canvi de cala pel vent"),
}


def plan(year):
    year.at(demo_year.START, "09:05", create_catalogue, year)
    for row in demo_year.table("9"):
        plan_course(year, row)


def closed(_year):
    """(codi, últim dia) dels cursos tancats del document: els tanca el 09 (`margins`)."""
    for row in demo_year.table("9"):
        if row["Estat a D"] == "Tancada":
            yield row["Codi"], course_sessions(row["Codi"])[-1][0]


# --- Catàlegs (3.2, 3.3 i 3.6) ----------------------------------------------------------------


# El document diu aquests dos tipus amb el nom curt que tenien abans de l'ENC-142 (b).
SHORT_NAMES = {"Sortida de busseig": "Immersió", "Sortida de medi ambient": "Medi ambient"}


def create_catalogue(year):
    by = year.get("admin", "cursos-demo")
    # Els cursos de gener es publiquen abans que l'instructor tingui la llicència de l'any vinent.
    business_settings.change(sessions.INSTRUCTOR_MODE_KEY, "warn", by)
    lists, projects = demo_year.tables("3.2")
    values = {row["Llista"]: row["Valors"].split("; ") for row in lists}
    for written in values["Tipus nous"]:
        name, department = re.fullmatch(r"(.+) \((.+)\)", written).groups()
        catalogue.create_outing_type(
            by=by, name=name, default_department=year.get("department", department)
        )
    for name in values["Subtipus de medi ambient"]:
        if "(ja hi és)" not in name:
            catalogue.create_subtype(by=by, name=name)
    for kind in OutingType.objects.all():
        year.put("outing_type", SHORT_NAMES.get(kind.name, kind.name), kind)
    for subtype in EnvironmentalSubtype.objects.all():
        year.put("subtype", subtype.name, subtype)
    environment = year.get("department", ENVIRONMENT)
    for row in projects:
        project = catalogue.create_project(
            by=by, name=row["Projecte"], objective=row["Objectiu"], department=environment
        )
        year.put("project", project.name, project)
    for row in demo_year.table("3.3"):
        # Un lloc no té zona, nivell ni text públic: van a les notes internes.
        level = f"Nivell habitual: {row['Nivell habitual']}. " if row["Nivell habitual"] else ""
        notes = f"Zona: {row['Zona']}. {level}{row['Nota pública']}."
        place = catalogue.create_place(by=by, name=row["Lloc"], notes=notes)
        year.put("place", place.name, place)
    for row in demo_year.table("3.6"):
        create_entry(year, by, row)


def create_entry(year, by, row):
    code, others = row["Codi d'aquest document"], row["Altres preus"]
    course = row["Classe"] == "Curs"
    places = {r["Catàleg"]: int(r["Places"]) for r in demo_year.table("9")}
    price = demo_year.cents(row["Preu"]) if row["Preu"] else 0
    outside = re.search(r"(\d+ €) no soci", others)
    own_level = year.get("level", code) if course else None
    entry = catalogue.create_entry(
        by=by,
        kind="course" if course else "speciality",
        name=row["Nom"],
        default_places=places.get(code, 6),
        price_member_cents=price,
        price_non_member_cents=demo_year.cents(outside[1]) if outside else price,
        reinforcement_price_cents=0 if course else None,
        department=year.get("department", "Escola"),
        level=own_level,
        official_level=own_level,
        description=row["Descripció"],
        open_to_non_members=bool(outside) or code in OPEN_ENTRIES,
        min_age=int(re.match(r"\d+", row["Edat mín."])[0]),
        min_level=year.get("level", row["Nivell previ"]) if row["Nivell previ"] else None,
    )  # fmt: skip
    year.put("entry", code, entry)
    if "Llicència del 1r any inclosa" in row["Descripció"]:
        catalogue.change_prices(
            entry, by=by, price_member_cents=price, price_non_member_cents=price,
            reinforcement_price_cents=0, valid_from=demo_year.START,
            note="El preu inclou la llicència del primer any.", includes_first_licence=True,
        )  # fmt: skip
    if others.startswith("Sense preu"):
        catalogue.set_active(entry, False, by=by)


# --- Cursos (9) -------------------------------------------------------------------------------


@cache
def _instructors() -> dict[str, str]:
    """Nom → usuari d'administració (2.1)."""
    rows = demo_year.table("2.1")
    return {row["Persona (núm. de soci)"].split(" (")[0]: row["Usuari"] for row in rows}


def course_sessions(code: str) -> list[tuple]:
    """Les línies «- **Teoria**, Aula FECDAS, 19:00-21:00: dt 14/10/2025, …» d'un curs."""
    pattern = r"- \*\*(\w+)[^*]*\*\*, ([^,]+), ([\d:]+)-([\d:]+): (.+)"
    return sorted(
        (datetime.datetime.strptime(day, "%d/%m/%Y").date(), start, end, KINDS[kind], place)
        for kind, place, start, end, days in re.findall(pattern, demo_year.text(code))
        for day in re.findall(r"\d\d/\d\d/\d{4}", days)
    )


def plan_course(year, row):
    code, programme = row["Codi"], course_sessions(row["Codi"])
    first, last = programme[0][0], programme[-1][0]
    login = _instructors()[row["Instructor"]]
    at = partial(_until_today, year)
    at(first - datetime.timedelta(days=30), "10:00", open_course, row, programme, login)
    for student in demo_year.table(code):
        day, method = student["Inscripció i pagament"].split(", ")
        at(year.day(day), "19:00", enrol, code, student["Alumne"].split()[0], method)
    at(first - datetime.timedelta(days=2), "20:00", _clock)
    at(first, programme[0][1], _clock)  # «en curs»
    for day, start, end, *_rest in programme:
        at(day, end, hold_session, code, day, start, login)
    if row["Estat a D"] == "En curs":
        return
    at(last, "22:00", finish_course, code, login)
    at(last + FILED_AFTER, "18:00", file_titles, code)
    if row["Estat a D"] == "Tancada":
        at(last + FILING_DONE_AFTER, "18:00", finish_titles, code, last)


def _until_today(year, day, hour, fact, *args):
    """Les sessions que encara han de venir (C12) no tenen cap fet."""
    if day <= year.today:
        year.at(day, hour, fact, year, *args)


def _clock(_year):
    states.advance_by_clock()


def open_course(year, row, programme, login, *, publish=True, **extra):
    by, entry = year.get("admin", "cursos-demo"), year.get("entry", row["Catàleg"])
    listed = next(r for r in demo_year.table("3.6") if r["Nom"] == entry.name)
    first, last = programme[0][0], programme[-1][0]
    centre = "Cursos" if listed["Classe"] == "Curs" else "Especialitats"
    if row["Catàleg"] == "BATEIG":
        centre = "Batejos"
    places = {place for *_rest, place in programme}
    if demo_year.cents(row["Preu"]) != entry.price_member_cents:
        price = demo_year.cents(row["Preu"])
        extra |= {"price_member_cents": price, "price_non_member_cents": price,
                  "price_override_note": listed["Altres preus"]}  # fmt: skip
    if {kind for *_rest, kind, _place in programme} == {Session.Kind.POOL}:
        extra["min_age"] = int(re.search(r"(\d+) a la piscina", listed["Edat mín."])[1])
    course = services.create_course(
        by=by, catalogue_entry=entry, title=row["Títol"], description=listed["Descripció"],
        starts_on=first, ends_on=last, max_places=int(row["Places"]),
        registration_closes_at=year._moment(first - datetime.timedelta(days=2), "20:00"),
        responsible=by.person, cost_centre=year.get("cost_centre", f"Escola/{centre}"),
        place=year.get("place", places.pop()) if len(places) == 1 else None,
        meeting_point=programme[0][4], **extra,
    )  # fmt: skip
    year.put("activity", row["Codi"], course)
    teacher = year.get("admin", login).person
    for day, start, end, kind, place in programme:
        sessions.add_session(
            course, by=by, kind=kind, place=year.get("place", place), instructors=[teacher],
            starts_at=year._moment(day, start), ends_at=year._moment(day, end),
            is_practice=kind != Session.Kind.THEORY,
        )  # fmt: skip
    if publish:
        states.publish(course, by=by)


def enrol(year, code, number, method=""):
    """Amb el compte propi o, si no en té, al taulell. Paga a l'acte, si diu amb quin mètode."""
    activity, person = year.get("activity", code), year.get("person", number)
    account = person.accounts.filter(kind=Account.Kind.PERSONAL).first()
    row = enrolments.enrol(
        activity,
        person,
        channel=Enrolment.Channel.ACCOUNT if account else Enrolment.Channel.DESK,
        actor=account or year.get("admin", "cursos-demo"),
    )
    if guardians.unauthorised(row):  # RN-M02-69: un menor, amb l'autorització ja apuntada
        guardians.authorise(row, by=year.get("admin", "cursos-demo"))
    year.put("enrolment", f"{code}/{number}", row)
    if method:
        pay(year, row.charge, method)


def _students(year, code):
    """(«C01/141», inscripció) dels alumnes confirmats d'un curs."""
    for row in demo_year.table(code):
        ref = f"{code}/{row['Alumne'].split()[0]}"
        yield ref, year.get("enrolment", ref)


def hold_session(year, code, day, start, login):
    by, date = year.get("admin", login), day.strftime("%d/%m/%Y")
    session = Session.objects.get(
        activity=year.get("activity", code), starts_at=year._moment(day, start)
    )
    for ref, row in _students(year, code):
        present = date not in ABSENT.get(ref, ())
        attendance.mark(row, session, present=present, by=by)
        if present and session.is_practice:
            result, notes = ASSESSED.get(ref, {}).get(date, (ACHIEVED, ""))
            assessment.assess(session, row, result=result, notes=notes, by=by)
    if (code, date) in INCIDENTS:
        kind, description = INCIDENTS[code, date]
        attendance.add_incident(
            session.activity, by=by, kind=kind, description=description, session=session
        )


def finish_course(year, code, login):
    """Resultats de l'instructor, certificats i curs fet."""
    teacher, manager = year.get("admin", login), year.get("admin", "cursos-demo")
    for ref, row in _students(year, code):
        reason = FAILED.get(ref, "")
        result = CourseOutcome.Result.FAIL if reason else CourseOutcome.Result.PASS
        certificates.record_outcome(row, result=result, reason=reason, by=teacher)
        if not reason:
            certificates.issue(row, by=manager)
        if ref == REINFORCED:
            reinforcement.propose(row, by=teacher, classes=1, reason=BUOYANCY)
    states.mark_done(year.get("activity", code), by=manager)


def _filings(year, code):
    return CertificationFiling.objects.filter(
        course_outcome__enrolment__activity=year.get("activity", code)
    )


def file_titles(year, code):
    for filing in _filings(year, code):
        filings.mark_filed(filing, by=year.get("admin", "secretaria-demo"))


def finish_titles(year, code, last):
    for filing in _filings(year, code).select_related("person__member", "target_level"):
        filings.mark_done(
            filing, by=year.get("admin", "secretaria-demo"), target_level=filing.target_level,
            number=f"PROVA-T-{filing.person.member.member_number}", issued_on=last,
        )  # fmt: skip
