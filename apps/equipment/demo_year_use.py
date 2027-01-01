"""El material que fa servir cadascú al conjunt «any» (docs/guies/dades-demo-any-material.md): els
lots (12.3), el que demana cada activitat (12.4), els lloguers (12.5) i què porta qui (12.6)."""

import datetime
import re
from collections import defaultdict
from functools import cache

from django.utils import timezone

from apps.activities.demo_year import course_sessions, missed
from apps.activities.models import Enrolment, Session
from apps.core import demo_year

from . import assignments, handover, need_changes, needs, rentals, typical
from .models import EquipmentAssignment, EquipmentItem, EquipmentNeed, EquipmentType

DAY = datetime.timedelta(days=1)
S = EquipmentAssignment.Status
FULL_SET = "Equip complet"
NOTHING = "Cap material"
BACK = "18:00"  # l'hora de tornar el material d'una sortida


def plan(year):
    done = {row["Codi"]: row for row in demo_year.table("10.1")}
    future = {row["Codi"]: row for row in demo_year.table("11")}
    plan_own_lists(year, done)
    plan_answers(year, done, future)
    plan_lots(year, done)
    plan_rentals(year, done, future)


def keeper(year):
    return year.get("admin", "material-demo")


def _code(person) -> str:
    return person.split()[0]


def _day_and_hour(written):
    """«D−4, 21:00» → («D−4», «21:00»)."""
    return written.split(", ")


# --- Què demana cada activitat (12.4) ----------------------------------------------------------


def plan_own_lists(year, done):
    """Just després d'obrir-la: les fetes, 25 dies abans; les futures, el D−12."""
    for row in demo_year.tables("12.4")[1]:
        for code in row["Activitats"].split(", "):
            opened = "D−12"
            if code in done:
                opened = max(year.day(done[code]["Dia"]) - 25 * DAY, demo_year.START)
            year.at(opened, "10:05", change_list, year, code, row["Canvi"])


def change_list(year, code, change):
    activity, by = year.get("activity", code), keeper(year)
    if change == NOTHING:
        kinds = {line.equipment_type: 0 for line in typical.activity_lines(activity)}
        typical.set_activity_lines(activity, kinds, by=by)
    else:
        typical.add_list(activity, year.get("equipment_list", change), by=by)


# --- Què porta cadascú (12.6) ------------------------------------------------------------------


def plan_answers(year, done, future):
    for code, row in done.items():
        if row["Nivell"] and row["Estat"] != "Cancel·lada":
            year.at(year.day(row["Dia"]) - 2 * DAY, "20:30", answer, year, code)
    for row in demo_year.table("9"):
        days = [day for day, _s, _e, kind, _p in course_sessions(row["Codi"]) if _practice(kind)]
        if days and min(days) - DAY <= year.today:
            year.at(min(days) - DAY, "20:30", answer, year, row["Codi"])
    for code in future:  # s'hi inscriuen entre D−10 i D−1
        for day in ("D−5", "D−1"):
            year.at(day, "20:45", answer, year, code)
    for row in demo_year.table("12.6"):
        if row["Quan"].startswith("D"):
            year.at(*_day_and_hour(row["Quan"]), change_answer, year, row)


def _practice(kind) -> bool:
    return kind != Session.Kind.THEORY


@cache
def _asked() -> dict:
    """{(activitat, persona): {material: talla}} del que necessita cadascú, de les tres taules. La
    talla, la de la peça; un equip complet llogat és el regulador, el jaquet i el neoprè."""
    asked = defaultdict(dict)
    pieces = {row["Codi"]: row for row in demo_year.table("12.1")}
    for row in demo_year.table("12.3"):
        mine = asked[row["Activitat"], _code(row["Persona"])]
        for piece in (pieces[code] for code in row["Peces"].split(", ")):
            mine[piece["Tipus"]] = piece["Litres"] or piece["Talla"]
    for row in demo_year.table("12.5"):
        full = row["Material"] == FULL_SET
        kinds = ("Jaquet", "Regulador", "Neoprè") if full else (row["Material"],)
        asked[row["Activitat"], _code(row["Persona"])] |= dict.fromkeys(kinds, "")
    for row in demo_year.table("12.6"):
        mine = asked[row["Activitat"], _code(row["Persona"])]
        if row["Quan"].startswith("D"):  # ho canvia després: en inscriure's va dir que el portava
            mine.pop(row["Material"], None)
        else:
            mine[row["Material"]] = row["Ara"].partition(", ")[2]
    return asked


def answer(year, code):
    """El que respon en inscriure's tothom que encara no ho ha dit."""
    activity = year.get("activity", code)
    rows = activity.enrolments.filter(
        status__in=(Enrolment.Status.CONFIRMED, Enrolment.Status.PENDING_PAYMENT)
    )
    people = {person: wanted for (where, person), wanted in _asked().items() if where == code}
    wanted = {year.get("person", person).pk: kinds for person, kinds in people.items()}
    for row in rows.exclude(pk__in=EquipmentNeed.objects.values("enrolment")):
        row.activity = activity
        needs.section_save(row, answers(row, wanted.get(row.person_id, {})))


def answers(enrolment, kinds) -> dict:
    """Les respostes del formulari: necessita `kinds` ({material: talla}) i la resta la porta."""
    data = {}
    for line in needs.asked(enrolment.activity):
        kind = line.equipment_type
        wanted = kind.name in kinds or "Tot" in kinds
        key = "need" if line.is_required else "want"
        data[f"{key}_{kind.pk}"] = needs.NEED if wanted else needs.OWN if line.is_required else ""
        if wanted:
            data |= measure(kind, kinds.get(kind.name, ""))
    return data


# Qui no ha dit la mida en una taula: la mitjana.
USUAL = {"Aletes": "42-43", "Escarpins": "42", "Ampolla": "12"}


def measure(kind, size) -> dict:
    if kind.sizing == EquipmentType.Sizing.SIZE:
        return {f"size_{kind.pk}": size or USUAL.get(kind.name, "M")}
    if kind.sizing == EquipmentType.Sizing.LITRES:
        return {f"litres_{kind.pk}": size or USUAL[kind.name]}
    return {}


def change_answer(year, row):
    """Ho canvia el soci des del seu compte, o el club."""
    number, size = _code(row["Persona"]), row["Ara"].partition(", ")[2]
    enrolment = year.get("enrolment", f"{row['Activitat']}/{number}")
    kind = EquipmentType.objects.get(name=row["Material"])
    lines = needs.asked(enrolment.activity)
    if row["Qui ho canvia"] == "El club":
        lines = [line for line in lines if line.equipment_type == kind]
        data = {f"need_{kind.pk}": needs.NEED} | measure(kind, size)
        seen = need_changes.state(need_changes.current(enrolment, lines))
        need_changes.change_for(enrolment, kind, data, by=keeper(year), seen=seen)
        return
    seen = need_changes.state(need_changes.current(enrolment, lines))
    data = answers(enrolment, {row["Material"]: size})
    need_changes.change_own(enrolment, data, by=year.get("account", number), seen=seen)


# --- Lots (12.3) -------------------------------------------------------------------------------


def plan_lots(year, outings):
    lots = defaultdict(list)  # activitat → [(persona, peces)] de cada sessió o del dia
    kept = set()  # qui no ha tornat el material: se'l va endur, encara que no s'hi presentés
    for row in demo_year.table("12.3"):
        code, person, pieces = row["Activitat"], _code(row["Persona"]), row["Peces"].split(", ")
        early = re.match(r"(Preparada|Lliurada) el (\S+)", row["Com queda"])
        if early:
            year.at(early[2], "10:00", prepare, year, code, person, pieces, early[1] == "Lliurada")
        else:
            lots[code].append((person, pieces))
        if review := re.match("A revisió: «(.+)»", row["Com queda"]):
            year.at(outings[code]["Dia"], "17:45", take_back, year, code, pieces[:1])
            year.at(outings[code]["Dia"], "17:50", take_back, year, code, pieces[1:2], review[1])
        if row["Com queda"] == "Sense tornar":
            kept.add((code, person))
        elif early is None and code in outings:
            year.at(outings[code]["Dia"], BACK, take_back, year, code, pieces)
    for code, rows in lots.items():
        if code in outings:
            absent = re.search(r"No es presenta el (\d+)", _people()[code]["Nota"])
            gone = {absent[1]} if absent and (code, absent[1]) not in kept else set()
            year.at(outings[code]["Dia"], outings[code]["Hora"], lend, year, code, rows, gone)
            continue
        for day, start, end, kind, _place in course_sessions(code):
            if not _practice(kind):
                continue
            session = (day, start)
            if day > year.today:
                year.at("D−1", "10:30", plan_session, year, code, rows, session)
                continue
            gone = {person for person, _p in rows if missed(code, person, f"{day:%d/%m/%Y}")}
            year.at(day, start, lend, year, code, rows, gone, session)
            every = [piece for _person, pieces in rows for piece in pieces]
            year.at(day, end, take_back, year, code, every)


@cache
def _people() -> dict:
    return {row["Codi"]: row for row in demo_year.table("10.2")}


def _items(codes) -> dict:
    return {item.code: item for item in EquipmentItem.objects.filter(code__in=codes)}


def assign(year, code, person, pieces, session=None) -> list[EquipmentAssignment]:
    """`session`: (dia, hora) de la classe, en un curs."""
    enrolment, items = year.get("enrolment", f"{code}/{person}"), _items(pieces)
    if session:
        session = Session.objects.get(
            activity=enrolment.activity_id, starts_at=year._moment(*session)
        )
    return [
        assignments.assign_club(enrolment, items[piece], session=session, by=keeper(year))
        for piece in pieces
    ]


def lend(year, code, rows, absent, session=None):
    """Assigna i lliura el lot de cadascú. Qui no hi és no el fa servir."""
    by = keeper(year)
    for person, pieces in rows:
        move = handover.mark_not_used if person in absent else handover.deliver
        for row in assign(year, code, person, pieces, session):
            move(row, by=by)


def prepare(year, code, person, pieces, delivered):
    """Assignat abans del dia; `delivered`, ja el té."""
    for row in assign(year, code, person, pieces):
        if delivered:
            handover.deliver(row, by=keeper(year))


def plan_session(year, code, rows, session):
    for person, pieces in rows:
        assign(year, code, person, pieces, session)


def take_back(year, code, pieces, fault=""):
    """Torna el que encara és fora. `fault`: la peça va a revisió, amb el que li passa."""
    for row in EquipmentAssignment.objects.filter(
        activity=year.get("activity", code), item__code__in=pieces, status=S.DELIVERED
    ):
        handover.give_back(row, by=keeper(year), to_review=bool(fault), note=fault)


# --- Lloguers (12.5) ---------------------------------------------------------------------------


def plan_rentals(year, done, future):
    """Tres dies abans, la llista al centre; el dia, es lliura i es torna."""
    rented = defaultdict(list)
    for row in demo_year.table("12.5"):
        rented[row["Activitat"]].append(row)
    for code, rows in rented.items():
        how = rows[0]["Com queda"]
        if code in future:
            send = None if how == "Sense llista" else not how.startswith("Llista per enviar")
            year.at("D−3", "11:00", rent, year, code, rows, send)
            for row in rows:
                if "ja no el vol" in row["Com queda"]:
                    year.at("D−1", "11:00", refuse, year, code, _code(row["Persona"]))
            continue
        day = year.day(done[code]["Dia"])
        year.at(day - 3 * DAY, "10:00", rent, year, code, rows, True)
        year.at(day - 2 * DAY, "20:40", enough, year, code, rows)
        if not how.startswith("Cancel·lat"):
            year.at(day, done[code]["Hora"], hand_over_rented, year, code, rows)


def rent(year, code, rows, send):
    """`send`: la llista feta i enviada; si és fals, només feta, i amb `None`, cap."""
    by = keeper(year)
    for row in rows:
        enrolment = year.get("enrolment", f"{code}/{_code(row['Persona'])}")
        full = row["Material"] == FULL_SET
        kind = EquipmentType.objects.get(name="Jaquet" if full else row["Material"])
        cost = demo_year.cents(row["Cost"]) if row["Cost"] else None
        # Sense dir-ne cap, el centre habitual del lloc.
        made = assignments.assign_rented(
            enrolment, kind, by=by, note=FULL_SET if full else "", cost_cents=cost
        )
    if send is not None:
        content = rentals.generate(year.get("activity", code), made.centre, by=by)
        if send:
            rentals.mark_sent(content.rental_list, by=by)


def enough(year, code, rows):
    """Amb l'equip complet ja en té prou: el regulador i el neoprè hi van a dins."""
    for row in rows:
        enrolment = year.get("enrolment", f"{code}/{_code(row['Persona'])}")
        if row["Material"] != FULL_SET or enrolment.status != Enrolment.Status.CONFIRMED:
            continue
        for need in EquipmentNeed.objects.filter(enrolment=enrolment, brings_own=False).exclude(
            equipment_type__name="Jaquet"
        ):
            need_changes.mark_enough(enrolment, need.equipment_type, True, by=keeper(year))


def hand_over_rented(year, code, rows):
    """El que s'ha llogat es lliura i es torna; «No s'ha fet servir», si no s'hi presenta."""
    unused = {_code(r["Persona"]) for r in rows if r["Com queda"] == "No s'ha fet servir"}
    people = {year.get("person", person).pk for person in unused}
    by = keeper(year)
    for row in EquipmentAssignment.objects.filter(
        activity=year.get("activity", code), origin=EquipmentAssignment.Origin.RENTED,
        status=S.PLANNED,
    ).select_related("enrolment"):  # fmt: skip
        if row.enrolment.person_id in people:
            handover.mark_not_used(row, by=by)
        else:
            handover.deliver(row, by=by)
            now = timezone.now()
            back = year._moment(timezone.localdate(now), BACK)
            handover.give_back(row, by=by, now=back)


def refuse(year, code, person):
    row = EquipmentAssignment.objects.get(
        enrolment=year.get("enrolment", f"{code}/{person}"), status=S.PLANNED
    )
    handover.cancel(row, by=keeper(year), refused=True)
