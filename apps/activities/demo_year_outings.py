"""Sortides, xerrades i trobades fetes i activitats futures del conjunt «any»
(docs/guies/dades-demo-any.md, 10 i 11)."""

import datetime
import re

from apps.core import demo_year

from . import attendance, cancellation, catalogue, environment, services, sessions, states
from .demo_year import ENVIRONMENT, enrol, open_course
from .models import Enrolment, Incident, RefundProposal, Session

DAY = datetime.timedelta(days=1)
PEOPLE = r"(G\d\d|\d{3})(?: ([TBFMD])\b)?"  # «124 B», «G06»
CAMERA = "Cal portar càmera; si no en tens, te la deixem."
# Pel lloc, el subtipus o el tipus (3.1). La jornada inclusiva i l'oberta no en diuen cap.
CENTRES = {
    "Fira de Cornellà": "Comunicació/Fires",
    "Neteja": f"{ENVIRONMENT}/Neteges",
    "Restauració": f"{ENVIRONMENT}/Restauració",
    "Cens de biodiversitat": f"{ENVIRONMENT}/Censos de biodiversitat",
    "Seguiment científic": f"{ENVIRONMENT}/Censos de biodiversitat",
    "Immersió": "Sortides/Immersions",
    "Sèniors": "Sortides/Immersions",
    "Trobada": "Sortides/Trobades",
    "Jornada oberta": "Sortides/Trobades",
    "Xerrada": "Història/Conferències",
}
# L'activitat feta de què cada una de les futures copia el lloc, el punt de trobada i el projecte.
LIKE = {
    "F01": "S29", "F02": "S01", "F03": "S08", "F04": "X03", "F05": "S04", "F07": "S16",
    "F08": "S12", "F12": "X03",
}  # fmt: skip
TEACHERS = {
    "F06": "instructor2-demo", "F09": "instructor2-demo",
    "F10": "instructor3-demo", "F11": "instructor3-demo",
}  # fmt: skip
PAYMENT_HOURS = 240  # el màxim: els pendents de pagar no caduquen l'endemà de la càrrega


def plan(year):
    year.at(demo_year.START, "09:06", create_missing_places, year)
    for row in _done():
        plan_done(year, row)
    done = {row["Codi"]: row for row in demo_year.table("10.1")}
    for row in demo_year.table("11"):
        plan_future(year, row, done)


def closed(year):
    """(codi, últim dia) de les activitats tancades del document: les tanca el 09 (`margins`)."""
    for row in _done():
        if row["Estat"] == "Tancada":
            yield row["Codi"], _last_day(year, row)


def _done():
    more = {row["Codi"]: row for row in demo_year.table("10.2")}
    return [more[row["Codi"]] | row for row in demo_year.table("10.1")]


def _last_day(year, row):
    day, last = year.day(row["Dia"]), re.search(r"Del \d+ al (\d+)/", row["Nota"])
    return day.replace(day=int(last[1])) if last else day


def create_missing_places(year):
    """Els llocs de 10.1 que no són a la taula 3.3."""
    known = {row["Lloc"] for row in demo_year.table("3.3")}
    for name in sorted({row["Lloc"] for row in demo_year.table("10.1")} - known):
        by = year.get("admin", "cursos-demo")
        year.put("place", name, catalogue.create_place(by=by, name=name))


# --- Fetes (10) -------------------------------------------------------------------------------


def plan_done(year, row):
    code, note, day = row["Codi"], row["Nota"], year.day(row["Dia"])
    ends = _last_day(year, row)
    limit = re.search(r"Inscripcions fins al ([\d/]+)", note)
    closes = year.day(limit[1]) if limit else day - 2 * DAY
    opens = max(day - 25 * DAY, demo_year.START)
    year.at(opens, "10:00", open_outing, year, row, day, ends, closes)

    people = re.findall(PEOPLE, row["Inscrits"])
    if waiting := re.search(r"espera[^:]*: ([\d, ]+)", note):
        people += re.findall(PEOPLE, waiting[1])
    leaver = re.search(r"inscrit el (\d{3}) \((\w)\): «(.+?); anul·lat (\d+) dies abans", note)
    if leaver:
        people.append(leaver.group(1, 2))
        gone = day - int(leaver[4]) * DAY
        year.at(gone, "12:00", leave, year, f"{code}/{leaver[1]}", leaver[3])
        year.at(gone, "18:00", refund, year, code)
    for order, (number, method) in enumerate(people):
        first_day = max(day - (21 - order) * DAY, demo_year.START)
        year.at(min(first_day, closes), "19:00", enrol, year, code, number, method)

    if row["Estat"] == "Cancel·lada":
        when, reason = re.search(r"Cancel·lada el (\S+): «(.+?)»", note).groups()
        year.at(when, "12:00", cancel, year, code, reason)
        year.at(when, "18:00", refund, year, code)
        return
    year.at(closes, "20:00", states.advance_by_clock)
    absent = re.search(r"No es presenta el (\d+)", note)
    year.at(ends, "21:00", hold, year, code, f"{code}/{absent[1]}" if absent else None)


def open_outing(year, row, day, ends, closes, *, publish=True, **extra):
    by, level = year.get("admin", "cursos-demo"), row["Nivell"]
    price = 0 if row["Preu"] == "Gratuïta" else demo_year.cents(row["Preu"])
    subtype, project = row["Subtipus"], row["Projecte"]
    centre = CENTRES.get(row["Lloc"]) or CENTRES[subtype or row["Tipus"]]
    centre = year.get("cost_centre", centre)
    outing = services.create_outing(
        by=by, outing_type=year.get("outing_type", row["Tipus"]),
        subtype=year.get("subtype", subtype) if subtype else None,
        project=year.get("project", project) if project else None,
        title=row["Títol"], description=describe(row), starts_on=day, ends_on=ends,
        registration_closes_at=year._moment(closes, "20:00"), max_places=int(row["Places"]),
        price_member_cents=price, price_non_member_cents=price,
        open_to_non_members=row["No socis"] == "Oberta",
        min_level=year.get("level", level) if level else None, licence_required=bool(level),
        place=year.get("place", row["Lloc"]), meeting_point=row["Punt de trobada"],
        department=centre.department, cost_centre=centre, responsible=by.person, **extra,
    )  # fmt: skip
    year.put("activity", row["Codi"], outing)
    until = re.search(r"Fins a les ([\d:]+)", row.get("Nota", ""))
    block = {"label": "Trobada", "starts_at": datetime.time.fromisoformat(row["Hora"])}
    if until:
        block |= {"label": row["Tipus"], "ends_at": datetime.time.fromisoformat(until[1])}
    sessions.set_programme(outing, [block], by=by)
    if publish:
        states.publish(outing, by=by)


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
        projects = {r["Projecte"]: r["Objectiu"] for r in demo_year.tables("3.2")[1]}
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
    missing = year.get("enrolment", absent) if absent else None
    for row in outing.enrolments.filter(status=Enrolment.Status.CONFIRMED):
        attendance.mark(row, present=row != missing, by=by)
    kinds = {str(kind.label).lower(): kind for kind in Incident.Kind}
    for where, kind, text in re.findall(r"(\w\d\d), (\w+), «(.+?)»", demo_year.text("10.5")):
        if where == code:
            attendance.add_incident(outing, by=by, kind=kinds[kind], description=text)
    states.mark_done(outing, by=by)
    for row in demo_year.table("10.3"):
        if row["Codi"] == code:
            kilos, hundredths = re.fullmatch(r"(\d+),(\d\d) kg", row["Residus"]).groups()
            environment.record_results(
                outing, by=by, waste_grams=int(kilos) * 1000 + int(hundredths) * 10,
                species=row["Espècies observades"].replace(", ", "\n"),
                observations=row["Observacions"],
            )  # fmt: skip


# --- Futures (11) -----------------------------------------------------------------------------


def plan_future(year, row, done):
    """Obertes dotze dies abans de la càrrega; s'hi inscriuen entre D−10 i D−1."""
    code, kind, first = row["Codi"], row["Tipus"], year.day(row["Quan"])
    fields = {"publish": row["Estat"] != "Esborrany", "payment_window_hours": PAYMENT_HOURS}
    if code in LIKE:
        sheet = done[LIKE[code]] | row | {
            "Tipus": kind.split(",")[0], "Hora": row["Quan"].split(", ")[1],
            "No socis": "Oberta" if "oberta a no socis" in kind else "No",
        }  # fmt: skip
        dates = (first, first, first - 2 * DAY)
        year.at("D−12", "10:00", open_outing, year, sheet, *dates, **fields)
    else:
        sheet = row | {"Catàleg": re.match(r"(?:Curs|Especialitat) (\w+)", kind)[1]}
        programme = future_programme(code, first)
        year.at("D−12", "10:00", open_course, year, sheet, programme, TEACHERS[code], **fields)
    for order, (number, method) in enumerate(re.findall(PEOPLE, row["Inscrits"])):
        pending = re.search(rf"{number}\)? pendent", row["Inscrits"])
        # L'Òscar Vilanova, soci pendent 157, és el «305» de l'apartat 6.3.
        who = "305" if number == "157" else number
        when = "D−1" if pending else f"D−{10 - order}"
        year.at(when, "19:00", enrol, year, code, who, method)
    if row["Estat"] == "Inscripcions tancades":
        year.at("D−1", "18:00", close_registration, year, code)
    elif row["Estat"].startswith("Cancel·lada"):
        year.at("D−1", "12:00", cancel, year, code, re.search("«(.+?)»", row["Estat"])[1])


def close_registration(year, code):
    by = year.get("admin", "cursos-demo")
    states.close_registration(year.get("activity", code), by=by)


def future_programme(code, first) -> list[tuple]:
    """Les sessions, amb l'horari i el lloc dels cursos iguals de l'apartat 9."""
    theory, pool, sea = Session.Kind.THEORY, Session.Kind.POOL, Session.Kind.SEA
    if code == "F06":
        return [(first, "10:00", "13:00", pool, "Piscina de Sant Adrià")]
    if code == "F10":
        days = (first, first + 7 * DAY)
        return [(day, "19:00", "21:30", theory, "Aula FECDAS") for day in days]
    if code == "F11":
        return [(first, "20:00", "22:00", sea, "Palamós")]
    # F09, com el C01: dimarts i dijous, cinc dissabtes i els dos últims caps de setmana.
    parts = [
        ([7 * week + day for week in range(5) for day in (0, 2)], "19:00", "21:00", theory),
        ([7 * week + 4 for week in range(5)], "10:00", "12:00", pool),
        ([7 * week + day for week in (7, 8) for day in (4, 5)], "09:00", "13:00", sea),
    ]
    places = {theory: "Aula FECDAS", pool: "Piscina de Sant Adrià", sea: "Palamós"}
    return sorted(
        (first + day * DAY, start, end, kind, places[kind])
        for days, start, end, kind in parts
        for day in days
    )
