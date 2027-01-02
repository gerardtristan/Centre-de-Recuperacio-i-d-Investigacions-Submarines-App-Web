"""Catàlegs i cursos del conjunt «any» (docs/guies/dades-demo-any-activitats.md, 3.2, 3.3, 3.6, 9 i
10.8)."""

import datetime
import re
from functools import cache, partial

from django.utils import timezone

from apps.accounts.models import Account
from apps.core import business_settings, demo_year
from apps.payments.demo_year import pay

from . import (
    assessment,
    attendance,
    catalogue,
    certificates,
    custom_fields,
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

ABSENT = "Falta"  # 9.1
# La feina que l'instructor encara té a mitges (MAN-91): una sessió de què ningú no ha passat llista
# (sense alumne) i una pràctica sense avaluar.
NO_ROLL, NOT_ASSESSED = "Sense llista", "Sense avaluar"
ASSESSED = {"No assolit": "not_achieved", "Necessita reforç": "needs_reinforcement"}
OLD_PRICES_UNTIL = datetime.date(2025, 7, 31)  # 3.6
NEW_PRICES_ON = "15/07/2025"


def plan(year):
    year.at(demo_year.START, "09:05", create_catalogue, year)
    for row in demo_year.tables("3.2")[2]:
        created = year.day(row["Creat"])
        if created > demo_year.START:
            year.at(created, "10:00", create_project, year, row)
        if row["Acabat"]:
            year.at(row["Acabat"], "10:00", finish_project, year, row["Projecte"])
    for row in demo_year.table("3.6"):
        if row["Codi d'aquest document"] in _old_prices():
            year.at(NEW_PRICES_ON, "17:00", change_prices, year, row)
        if retired := re.search(r"fitxa inactiva des de l'(\S+)", row["Altres preus"]):
            year.at(retired[1].zfill(10), "10:00", retire_entry, year, row)
    for row in demo_year.table("9"):
        plan_course(year, row)


def closed(_year):
    """(codi, últim dia) dels cursos tancats del document: els tanca el 09 (`margins`)."""
    for row in demo_year.table("9"):
        if row["Estat a D"] == "Tancada":
            yield row["Codi"], course_sessions(row["Codi"])[-1][0]


# --- Catàlegs (3.2, 3.3 i 3.6) ----------------------------------------------------------------


TRAITS = {
    "busseig": "is_diving", "inscripció": "has_enrolment", "preu": "has_price",
    "medi ambient": "is_environmental", "web": "on_web",
}  # fmt: skip


def create_catalogue(year):
    by = year.get("admin", "cursos-demo")
    # Els cursos de gener es publiquen abans que l'instructor tingui la llicència de l'any vinent.
    business_settings.change(sessions.INSTRUCTOR_MODE_KEY, "warn", by)
    kinds, subtypes, projects = demo_year.tables("3.2")
    for row in kinds:
        written = row["Com és"].lower().split("; ")
        traits = {field: word in written for word, field in TRAITS.items()}
        if row["Origen"].startswith("Ja hi és"):
            # El document en diu el nom curt que tenien abans de l'ENC-142 (b).
            name = re.search("«(.+)»", row["Origen"])
            kind = OutingType.objects.get(name=name[1] if name else row["Tipus"])
            catalogue.set_outing_type_traits(kind, by=by, **traits)
        else:
            kind = catalogue.create_outing_type(
                by=by, name=row["Tipus"],
                default_department=year.get("department", row["Departament"]), **traits,
            )  # fmt: skip
        year.put("outing_type", row["Tipus"], kind)
    for row in subtypes:
        if row["Origen"] != "Ja hi és":
            catalogue.create_subtype(by=by, name=row["Subtipus"])
        year.put("subtype", row["Subtipus"],
                 EnvironmentalSubtype.objects.get(name=row["Subtipus"]))  # fmt: skip
    for row in projects:
        if year.day(row["Creat"]) == demo_year.START:
            create_project(year, row)
    for row in demo_year.table("3.3"):
        # Un lloc no té zona, nivell ni text públic: van a les notes internes.
        level = f"Nivell habitual: {row['Nivell habitual']}. " if row["Nivell habitual"] else ""
        notes = f"Zona: {row['Zona']}. {level}{row['Nota pública']}."
        place = catalogue.create_place(
            by=by, name=row["Lloc"], notes=notes,
            latitude=row["Latitud"], longitude=row["Longitud"],
        )  # fmt: skip
        year.put("place", place.name, place)
    for row in demo_year.table("3.6"):
        create_entry(year, by, row)
    create_custom_fields(year, by)


def create_project(year, row):
    project = catalogue.create_project(
        by=year.get("admin", "cursos-demo"), name=row["Projecte"], objective=row["Objectiu"],
        department=year.get("department", ENVIRONMENT),
    )  # fmt: skip
    year.put("project", project.name, project)


def finish_project(year, name):
    by = year.get("admin", "cursos-demo")
    catalogue.set_project_finished(year.get("project", name), True, by=by)


def create_custom_fields(year, by):
    """Les dades pròpies de l'apartat 10.8, en el mateix ordre."""
    kinds = {
        "Nombre": "number", "Import": "euros", "Text curt": "text", "Text llarg": "long_text",
        "Sí o no": "yes_no", "Data": "date", "Una opció": "choice", "Diverses opcions": "choices",
    }  # fmt: skip
    for order, row in enumerate(demo_year.table("10.8"), start=1):
        types = [year.get("outing_type", n) for n in row["Tipus d'activitat"].split("; ") if n]
        field = custom_fields.create(
            by=by, name=row["Camp"], kind=kinds[row["Tipus de dada"]], unit=row["Unitat"],
            options=row["Opcions"].replace("; ", "\n"), help_text=row["Ajuda"], order=order,
            shown_in="results" if row["On surt"] == "Resultats" else "activity",
            required=row["Obligatori"] == "Sí", outing_types=types,
        )  # fmt: skip
        year.put("custom_field", field.name, field)


@cache
def _old_prices() -> dict[str, dict]:
    return {row["Codi"]: row for row in demo_year.tables("3.6")[1]}


def _prices(row, outside) -> dict:
    """Soci i no soci, en cèntims. Sense preu de no soci, el mateix."""
    price = demo_year.cents(row["Preu"])
    return {
        "price_member_cents": price,
        "price_non_member_cents": demo_year.cents(outside) if outside else price,
        "reinforcement_price_cents": 0 if row.get("Classe") == "Curs" else None,
    }


def _outside(row) -> str:
    found = re.search(r"(\d+ €) no soci", row["Altres preus"])
    return found[1] if found else ""


def create_entry(year, by, row):
    """La fitxa, amb el preu que tenia a l'inici."""
    code = row["Codi d'aquest document"]
    course = row["Classe"] == "Curs"
    places = {r["Catàleg"]: int(r["Places"]) for r in demo_year.table("9")}
    old = _old_prices().get(code)
    prices = _prices(row | old, old["No soci"]) if old else _prices(row, _outside(row))
    own_level = year.get("level", code) if course else None
    entry = catalogue.create_entry(
        by=by,
        kind="course" if course else "speciality",
        name=row["Nom"],
        default_places=places.get(code, 6),
        department=year.get("department", "Escola"),
        level=own_level,
        official_level=own_level,
        description=row["Descripció"],
        open_to_non_members=bool(_outside(row)) or code in OPEN_ENTRIES,
        min_age=int(re.match(r"\d+", row["Edat mín."])[0]),
        min_level=year.get("level", row["Nivell previ"]) if row["Nivell previ"] else None,
        **prices,
    )  # fmt: skip
    year.put("entry", code, entry)
    if "Llicència del 1r any inclosa" in row["Descripció"]:
        catalogue.change_prices(
            entry, by=by, valid_from=demo_year.START, includes_first_licence=True,
            note="El preu inclou la llicència del primer any.", **prices,
        )  # fmt: skip


def change_prices(year, row):
    catalogue.change_prices(
        year.get("entry", row["Codi d'aquest document"]), by=year.get("admin", "cursos-demo"),
        valid_from=OLD_PRICES_UNTIL + datetime.timedelta(days=1),
        note="Preus de la temporada 2025-2026, aprovats per la junta.",
        **_prices(row, _outside(row)),
    )  # fmt: skip


def retire_entry(year, row):
    entry = year.get("entry", row["Codi d'aquest document"])
    catalogue.set_active(entry, False, by=year.get("admin", "cursos-demo"))


# --- Cursos (9) -------------------------------------------------------------------------------


@cache
def instructors() -> dict[str, str]:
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


@cache
def needed() -> dict:
    """{(curs, classe): quants instructors en calen} (9.3)."""
    return {(r["Curs"], KINDS[r["Mena"]]): int(r["En calen"]) for r in demo_year.table("9.3")}


@cache
def substitutes() -> dict:
    """{(curs, dia): qui dona la classe en lloc del de sempre} (9.3)."""
    return {(r["Curs"], r["Dia"]): r["La dona"] for r in demo_year.tables("9.3")[2]}


def plan_course(year, row):
    code, programme = row["Codi"], course_sessions(row["Codi"])
    first, last = programme[0][0], programme[-1][0]
    login = instructors()[row["Instructor"]]
    at = partial(_until_today, year)
    at(first - datetime.timedelta(days=30), "10:00", open_course, row, programme, login)
    for student in demo_year.table(code):
        day, method = student["Inscripció i pagament"].split(", ")
        at(year.day(day), "19:00", enrol, code, student["Alumne"].split()[0], method)
    if waiting := re.search(r"espera[^:]*: ([\d, ]+)", demo_year.text(code)):
        for number in waiting[1].split(", "):
            at(first - datetime.timedelta(days=4), "19:00", enrol, code, number)
    at(first - datetime.timedelta(days=2), "20:00", _clock)
    at(first, programme[0][1], _clock)  # «en curs»
    for day, start, end, *_rest in programme:
        held_by = instructors().get(substitutes().get((code, f"{day:%d/%m/%Y}")), login)
        at(day, end, hold_session, code, day, start, held_by)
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
    code = re.match(r"\w+", row["Catàleg"])[0]
    listed = next(r for r in demo_year.table("3.6") if r["Codi d'aquest document"] == code)
    first, last = programme[0][0], programme[-1][0]
    centre = "Cursos" if listed["Classe"] == "Curs" else "Especialitats"
    if row["Catàleg"] == "BATEIG":
        centre = "Batejos"
    places = {place for *_rest, place in programme}
    today = timezone.localdate()
    price = demo_year.cents(row["Preu"])
    if price != catalogue.price_on(entry, today).price_member_cents:
        prices = _old_prices()[code] if today <= OLD_PRICES_UNTIL else listed
        extra |= {"price_member_cents": price, "price_non_member_cents": price,
                  "price_override_note": prices["Altres preus"]}  # fmt: skip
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
            instructors_needed=needed().get((row["Codi"], kind), 1),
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
    if method and row.charge_id:  # a la llista d'espera encara no es paga
        pay(year, row.charge, method)


@cache
def noted(code) -> dict:
    """Apartat 9.1: {(alumne, dia): (què passa, nota)} d'un curs."""
    return {
        (row["Alumne"], day): (row["Què passa"], row["Nota"])
        for row in demo_year.table("9.1")
        if row["Curs"] == code
        for day in row["Dies"].split(", ")
    }


def missed(code, number, day: str) -> bool:
    return noted(code).get((number, day), ("",))[0] == ABSENT


def _students(year, code):
    """(«141», inscripció) dels alumnes confirmats d'un curs."""
    for row in demo_year.table(code):
        number = row["Alumne"].split()[0]
        yield number, year.get("enrolment", f"{code}/{number}")


def hold_session(year, code, day, start, login):
    by, date = year.get("admin", login), day.strftime("%d/%m/%Y")
    if noted(code).get(("", date), ("",))[0] == NO_ROLL:
        return
    session = Session.objects.get(
        activity=year.get("activity", code), starts_at=year._moment(day, start)
    )
    for number, row in _students(year, code):
        what, note = noted(code).get((number, date), ("", ""))
        attendance.mark(row, session, present=what != ABSENT, by=by)
        if what not in (ABSENT, NOT_ASSESSED) and session.is_practice:
            result = ASSESSED.get(what, "achieved")
            assessment.assess(session, row, result=result, notes=note, by=by)
    for row in demo_year.tables("9.1")[2]:
        if (row["Curs"], row["Dia"]) == (code, date):
            attendance.add_incident(
                session.activity, by=by, kind=incident_kind(row["Mena"]),
                description=row["Descripció"], session=session,
            )  # fmt: skip


def incident_kind(written: str) -> str:
    return next(kind for kind in Incident.Kind if str(kind.label).lower() == written.lower())


def finish_course(year, code, login):
    """Resultats de l'instructor, certificats i curs fet. Qui només necessita reforç té la
    proposta oberta."""
    teacher, manager = year.get("admin", login), year.get("admin", "cursos-demo")
    failed = {r["Alumne"]: r["Motiu"] for r in demo_year.tables("9.1")[1] if r["Curs"] == code}
    for number, row in _students(year, code):
        reason = failed.get(number, "")
        result = CourseOutcome.Result.FAIL if reason else CourseOutcome.Result.PASS
        certificates.record_outcome(row, result=result, reason=reason, by=teacher)
        if not reason:
            certificates.issue(row, by=manager)
        if reason.startswith("Pendent de reforç"):
            what = reason.split(": ")[1].rstrip(".")
            reinforcement.propose(row, by=teacher, classes=1, reason=what[0].upper() + what[1:])
    states.mark_done(year.get("activity", code), by=manager)


def _filings(year, code):
    return CertificationFiling.objects.filter(
        course_outcome__enrolment__activity=year.get("activity", code)
    )


def file_titles(year, code):
    todo = {row["Codi"]: row["Què hi falta"] for row in demo_year.table("10.7")}.get(code, "")
    left = re.search(r"la titulació del (\d+)", todo)
    for filing in _filings(year, code):
        if left and filing.person_id == year.get("person", left[1]).pk:
            continue
        filings.mark_filed(filing, by=year.get("admin", "secretaria-demo"))


def finish_titles(year, code, last):
    numbers = {row.person_id: number for number, row in _students(year, code)}
    for filing in _filings(year, code).select_related("target_level"):
        filings.mark_done(
            filing, by=year.get("admin", "secretaria-demo"), target_level=filing.target_level,
            number=f"PROVA-T-{numbers[filing.person_id]}", issued_on=last,
        )  # fmt: skip
