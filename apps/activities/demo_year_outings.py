"""Sortides, xerrades i trobades fetes i activitats futures del conjunt «any»
(docs/guies/dades-demo-any.md, 10 i 11)."""

import datetime
import re
from decimal import Decimal
from functools import cache

from django.utils import timezone

from apps.core import demo_year
from apps.core.permissions import effective_permissions

from . import (
    attendance,
    cancellation,
    catalogue,
    demo_year_cases,
    duplicate,
    environment,
    moving,
    services,
    sessions,
    states,
)
from .demo_year import (
    ENVIRONMENT,
    course_sessions,
    enrol,
    incident_kind,
    instructors,
    open_course,
)
from .models import Enrolment, RefundProposal

DAY = datetime.timedelta(days=1)
PEOPLE = r"\b(G\d\d|\d{2,3})\b(?: ([TBFMD])\b)?"  # «124 B», «G06», «67»
CAMERA = "Cal portar càmera; si no en tens, te la deixem."
# Pel lloc o el tipus (3.1); les de medi ambient, pel subtipus (3.2). Una reunió no en té.
CENTRES = {
    "Fira de Cornellà": "Comunicació/Fires",
    "Immersió": "Sortides/Immersions",
    "Sèniors": "Sortides/Immersions",
    "Trobada": "Sortides/Trobades",
    "Jornada oberta": "Sortides/Trobades",
    "Xerrada": "Història/Conferències",
    "Jornada amb entitats": "Sortides/Trobades",
}
PAYMENT_HOURS = 240  # el màxim: els pendents de pagar no caduquen l'endemà de la càrrega


def plan(year):
    year.at(demo_year.START, "09:06", create_missing_places, year)
    for row in _done():
        plan_done(year, row)
    done = {row["Codi"]: row for row in demo_year.table("10.1") + demo_year.table("9")}
    for row in demo_year.table("11"):
        plan_future(year, row, done)
    demo_year_cases.plan(year)


def closed(year):
    """(codi, últim dia) de les activitats que tanca el 09 (`margins`): les tancades del document i
    les cancel·lades, que ja ho han tornat tot."""
    for row in _done():
        if row["Estat"] != "Feta":
            yield row["Codi"], _last_day(year, row)


def _done():
    more = {row["Codi"]: row for row in demo_year.table("10.2")}
    return [more[row["Codi"]] | row for row in demo_year.table("10.1")]


@cache
def _joined() -> dict[str, str]:
    """{número de soci: dia de l'alta} (4)."""
    return {row["Núm."]: row["Alta"] for row in demo_year.table("4")}


def _last_day(year, row):
    day, last = year.day(row["Dia"]), re.search(r"Del \d+ al (\d+)/", row["Nota"])
    return day.replace(day=int(last[1])) if last else day


def create_missing_places(year):
    """Els llocs de les activitats de busseig de 10.1 que no són a la taula 3.3."""
    by = year.get("admin", "cursos-demo")
    known = {row["Lloc"] for row in demo_year.table("3.3")}
    needed = {r["Lloc"] for r in demo_year.table("10.1") if _diving(year, r["Tipus"])}
    for name in sorted(needed - known):
        year.put("place", name, catalogue.create_place(by=by, name=name))


def _diving(year, kind) -> bool:
    return year.get("outing_type", kind).is_diving


# --- Fetes (10) -------------------------------------------------------------------------------


def plan_done(year, row):
    code, note, day = row["Codi"], row["Nota"], year.day(row["Dia"])
    ends = _last_day(year, row)
    limit = re.search(r"Inscripcions fins al ([\d/]+)", note)
    closes = year.day(limit[1]) if limit else day - 2 * DAY
    first, moved = day, re.search(r"era el (\S+) i es va moure el (\S+) per (.+)", note)
    if moved:
        first = year.day(moved[1])
        year.at(moved[2], "12:00", move, year, code, day, closes, moved[3])
    opens = max(first - 25 * DAY, demo_year.START)
    year.at(opens, "10:00", open_outing, year, row, first, ends - (day - first),
            closes - (day - first))  # fmt: skip

    people = re.findall(PEOPLE, row["Inscrits"])
    if waiting := re.search(r"espera[^:]*: ([\d, ]+)", note):
        people += re.findall(PEOPLE, waiting[1])
    leaver = re.search(r"inscrit el (\d{2,3}) \((\w)\): «(.+?); anul·lat (\d+) dies abans", note)
    if leaver:
        people.append(leaver.group(1, 2))
        gone = day - int(leaver[4]) * DAY
        year.at(gone, "12:00", leave, year, f"{code}/{leaver[1]}", leaver[3])
        year.at(gone, "18:00", refund, year, code)
    for order, (number, method) in enumerate(people):
        first_day = max(day - (21 - order) * DAY, demo_year.START)
        before = first_day - (day - first)
        if moved and before.month == first_day.month:  # ja hi era quan es va moure
            first_day = before
        if number in _joined():
            first_day = max(first_day, year.day(_joined()[number]) + DAY)
        year.at(min(first_day, closes), "19:00", enrol, year, code, number, method)

    if row["Estat"] == "Cancel·lada":
        when, reason = re.search(r"Cancel·lada el (\S+): «(.+?)»", note).groups()
        year.at(when, "12:00", cancel, year, code, reason)
        year.at(when, "18:00", refund, year, code)
        return
    year.at(closes, "20:00", states.advance_by_clock)
    absent = re.search(r"No es presenta el (\d+)", note)
    year.at(ends, "21:00", hold, year, code, absent and absent[1])


def move(year, code, day, closes, reason):
    """Des del calendari; després, la data límit nova."""
    by, outing = year.get("admin", "cursos-demo"), year.get("activity", code)
    told = {"by": by, "granted": effective_permissions(by)}
    seen = moving.preview(outing, day, **told).stamp
    moving.move(outing, day, seen=seen, reason=reason[0].upper() + reason[1:], **told)
    services.update_activity(
        year.get("activity", code), by=by, registration_closes_at=year._moment(closes, "20:00")
    )


def open_outing(year, row, day, ends, closes, *, publish=True, **extra):
    by, level = year.get("admin", "cursos-demo"), row["Nivell"]
    price = 0 if row["Preu"] == "Gratuïta" else demo_year.cents(row["Preu"])
    subtype, project = row["Subtipus"], row["Projecte"]
    kind, place = year.get("outing_type", row["Tipus"]), row["Lloc"]
    centres = {r["Subtipus"]: f"{ENVIRONMENT}/{r['Centre de cost']}"
               for r in demo_year.tables("3.2")[1]}  # fmt: skip
    centre = CENTRES.get(place) or centres.get(subtype) or CENTRES.get(row["Tipus"])
    centre = year.get("cost_centre", centre) if centre else None
    where = {"place": year.get("place", place)} if kind.is_diving else {"place_text": place}
    standard = (
        catalogue.standard_price_on(where["place"], timezone.localdate())
        if kind.is_diving
        else None
    )
    if standard and standard.price_member_cents != price:
        extra["price_override_note"] = (
            "El preu que ens ha fet el centre aquell dia." if price else "La paga el projecte."
        )
    outing = services.create_outing(
        by=by, outing_type=kind, subtype=year.get("subtype", subtype) if subtype else None,
        project=year.get("project", project) if project else None,
        title=row["Títol"], description=describe(row), starts_on=day, ends_on=ends,
        registration_closes_at=year._moment(closes, "20:00"), max_places=int(row["Places"]),
        price_member_cents=price, price_non_member_cents=price,
        open_to_non_members=row["No socis"] == "Oberta",
        min_level=year.get("level", level) if level else None, licence_required=bool(level),
        meeting_point=row["Punt de trobada"], responsible=by.person,
        department=centre.department if centre else kind.default_department, cost_centre=centre,
        custom=custom_values(year, row["Codi"], "Fitxa"),
        **where, **extra,
    )  # fmt: skip
    year.put("activity", row["Codi"], outing)
    sessions.set_programme(outing, _programme(row), by=by)
    if publish:
        states.publish(outing, by=by)


def _programme(row) -> list[dict]:
    """El de 10.9 o, si no hi és, l'hora de trobada."""
    hour = datetime.time.fromisoformat
    blocks = [
        {
            "label": r["Què"], "starts_at": hour(r["De"]),
            "ends_at": hour(r["A"]) if r["A"] else None, "responsible_label": r["Qui"],
        }
        for r in demo_year.table("10.9")
        if r["Codi"] == row["Codi"]
    ]  # fmt: skip
    if blocks:
        return blocks
    until = re.search(r"Fins a les ([\d:]+)", row.get("Nota", ""))
    block = {"label": "Trobada", "starts_at": hour(row["Hora"])}
    if until:
        block |= {"label": row["Tipus"], "ends_at": hour(until[1])}
    return [block]


def describe(row) -> str:
    """Dues o tres frases: el lloc, el projecte o el punt de trobada, i la càmera."""

    def after_colon(text):
        return f"{text[0].lower()}{text[1:]}."

    site = next((r for r in demo_year.table("3.3") if r["Lloc"] == row["Lloc"]), None)
    if site and site["Nivell habitual"]:
        phrases = [f"{site['Lloc']}: {after_colon(site['Nota pública'])}"]
    else:
        phrases = [f"Lloc: {row['Lloc']}."]
    if row["Projecte"]:
        projects = {r["Projecte"]: r["Objectiu"] for r in demo_year.tables("3.2")[2]}
        phrases.append(f"Projecte {row['Projecte']}: {after_colon(projects[row['Projecte']])}")
    else:
        phrases.append(f"Ens trobem a les {row['Hora']}: {row['Punt de trobada']}.")
    if row["Tipus"] == "Medi ambient":
        phrases.append(CAMERA)
    return " ".join(phrases)


def leave(year, ref, reason):
    """Una persona s'esborra des del seu compte."""
    row = year.get("enrolment", ref)
    account = row.person.accounts.get(kind="personal")
    cancellation.cancel_enrolment(row, by=account, reason=reason)


def cancel(year, code, reason):
    cancellation.cancel_activity(
        year.get("activity", code), by=year.get("admin", "cursos-demo"), reason=reason
    )


def refund(year, code):
    """El tresorer torna tot el que l'activitat té proposat de tornar; el seu, l'administrador
    (P-1274)."""
    treasurer, admin = year.get("admin", "tresorer-demo"), year.get("admin", "admin-demo")
    for proposal in RefundProposal.objects.filter(
        enrolment__activity=year.get("activity", code), status=RefundProposal.Status.PROPOSED
    ):
        own = proposal.charge.person_id == treasurer.person_id
        cancellation.decide_refund(
            proposal, approve=True, note=f"Devolució íntegra: {proposal.reason}",
            by=admin if own else treasurer,
        )  # fmt: skip


def hold(year, code, absent):
    """El vespre del dia: llista, incidència, «feta» i resultats ambientals."""
    by, outing = year.get("admin", "cursos-demo"), year.get("activity", code)
    todo = {row["Codi"]: row["Què hi falta"] for row in demo_year.table("10.7")}.get(code, "")
    left = re.findall(r"\d{2,3}", todo) if todo.startswith("Passar llista") else []
    unmarked = {year.get("person", number).pk for number in left}
    missing = year.get("person", absent).pk if absent else None
    for row in outing.enrolments.filter(status=Enrolment.Status.CONFIRMED):
        if row.person_id not in unmarked:
            attendance.mark(row, present=row.person_id != missing, by=by)
    for where, kind, text in re.findall(r"(\w\d\d), (\w+), «(.+?)»", demo_year.text("10.5")):
        if where == code:
            attendance.add_incident(outing, by=by, kind=incident_kind(kind), description=text)
    states.mark_done(outing, by=by)
    if code in _results():
        row = _results()[code]
        environment.record_results(
            outing, by=by, waste_grams=int(_number(row["Residus"]) * 1000),
            species=row["Espècies observades"].replace(", ", "\n"),
            observations=row["Observacions"], custom=custom_values(year, code, "Resultats", row),
        )  # fmt: skip


@cache
def _results() -> dict[str, dict]:
    """Les files de 10.3 amb les mesures de 10.6; «Plàstic (kg)» és el camp «Plàstic»."""
    measures = {
        row["Codi"]: {name.split(" (")[0]: value for name, value in row.items()}
        for row in demo_year.table("10.6")
    }
    return {row["Codi"]: measures[row["Codi"]] | row for row in demo_year.table("10.3")}


def _number(written) -> Decimal:
    return Decimal(written.split()[0].replace(".", "").replace(",", "."))


def custom_values(year, code, where, measures=()) -> dict:
    """{id del camp: valor} de les dades pròpies (10.8) que surten a `where`: les mesures de la
    primera taula de 10.6 i les de la segona."""
    others = {r["Camp"]: r["Valor"] for r in demo_year.tables("10.6")[1] if r["Codi"] == code}
    written = {**dict(measures), **others}
    return {
        year.get("custom_field", field["Camp"]).pk: _value(field["Tipus de dada"], found)
        for field in demo_year.table("10.8")
        if field["On surt"] == where and (found := written.get(field["Camp"]))
    }


def _value(kind, written):
    if kind == "Nombre":
        return _number(written)
    if kind == "Import":
        return demo_year.cents(written)
    if kind == "Sí o no":
        return "yes" if written == "Sí" else "no"
    if kind == "Data":
        return datetime.datetime.strptime(written, "%d/%m/%Y").date()
    return written.split("; ") if kind == "Diverses opcions" else written


# --- Futures (11) -----------------------------------------------------------------------------


def plan_future(year, row, done):
    """Obertes dotze dies abans de la càrrega; s'hi inscriuen entre D−10 i D−1."""
    code, kind = row["Codi"], row["Tipus"]
    when, *hour = re.sub(r" (fins|i) .+?(?=,|$)", "", row["Quan"]).split(", ")
    first = year.day(when)
    fields = {"publish": row["Estat"] != "Esborrany", "payment_window_hours": PAYMENT_HOURS}
    like, _with, teacher = row["Com"].partition(" amb ")
    if like.endswith(", duplicada"):
        year.at("D−12", "10:00", copy_outing, year, row, like.removesuffix(", duplicada"), first)
        return
    model = done[like]
    if "Catàleg" not in model:
        name, *more = kind.split(", ")
        sheet = model | row | {
            "Tipus": name, "Hora": hour[0],
            "No socis": "Oberta" if "oberta a no socis" in kind else "No",
            "Subtipus": next((r["Subtipus"] for r in demo_year.tables("3.2")[1]
                              if r["Subtipus"].lower().split()[0] in more), ""),
            "Projecte": next((r["Projecte"] for r in demo_year.tables("3.2")[2]
                              if r["Projecte"] in more), ""),
        }  # fmt: skip
        # Una tanca sola, sense ningú: és el cas de l'avís de la RN-M09-14.
        alone = row["Estat"].endswith("sense ningú apuntat")
        dates = (first, first, year.day("D−1") if alone else first - 2 * DAY)
        if alone:
            year.at("D−1", "20:01", states.advance_by_clock)
        year.at("D−12", "10:00", open_outing, year, sheet, *dates, **fields)
    else:
        sheet = row | {"Catàleg": model["Catàleg"]}
        sessions_like = course_sessions(like)
        programme = [(first + (day - sessions_like[0][0]), *rest) for day, *rest in sessions_like]
        login = instructors()[teacher or model["Instructor"]]
        year.at("D−12", "10:00", open_course, year, sheet, programme, login, **fields)
    for order, (number, method) in enumerate(re.findall(PEOPLE, row["Inscrits"])):
        pending = re.search(rf"{number}\)? pendent", row["Inscrits"])
        # L'Òscar Vilanova, soci pendent 174, és el «305» de l'apartat 6.3.
        who = "305" if number == "174" else number
        when = "D−1" if pending else f"D−{10 - order}"
        year.at(when, "19:00", enrol, year, code, who, method)
    if row["Estat"] == "Inscripcions tancades":
        year.at("D−1", "18:00", close_registration, year, code)
    elif row["Estat"].startswith("Cancel·lada"):
        year.at("D−1", "12:00", cancel, year, code, re.search("«(.+?)»", row["Estat"])[1])


def copy_outing(year, row, like, day):
    by, price = year.get("admin", "cursos-demo"), demo_year.cents(row["Preu"])
    copy = duplicate.duplicate(year.get("activity", like), day, by=by)
    services.update_activity(
        copy, by=by, price_member_cents=price, price_non_member_cents=price,
        price_override_note="El preu d'aquesta temporada.",
    )  # fmt: skip
    year.put("activity", row["Codi"], copy)


def close_registration(year, code):
    by = year.get("admin", "cursos-demo")
    states.close_registration(year.get("activity", code), by=by)
