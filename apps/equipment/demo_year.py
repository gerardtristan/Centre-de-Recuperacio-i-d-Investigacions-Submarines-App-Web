"""Centres, tarifes i material del conjunt «any» (docs/guies/dades-demo-any.md, 3.4, 3.8 i 12)."""

import datetime
import re
from collections import defaultdict

from django.utils import timezone

from apps.activities.demo_year import ABSENT, course_sessions
from apps.activities.models import Enrolment, Session
from apps.core import demo_year

from . import (
    assignments,
    centres,
    handover,
    inventory,
    lists,
    needs,
    rentals,
    reviews,
    tasks,
    typical,
    usage_rates,
)
from .models import EquipmentAssignment, EquipmentItem, EquipmentReview, EquipmentType

DAY = datetime.timedelta(days=1)
FULL_SET = "Equip complet"  # el tipus de la línia és el jaquet, com a `demo_data`

# 12.2, en prosa. Les revisions «aptes», pel codi; el que és al taller, amb la nota.
TANKS = ("AMP-01", "AMP-02", "AMP-03", "AMP-04", "AMQ-01", "AMQ-02")
REGULATORS = ("REG-01", "REG-02", "REG-03", "REG-04", "REG-05", "REG-06")
TANKS_ON, REGULATORS_ON, AGAIN_ON = "09/09/2025", "20/11/2025", "18/11/2026"
KIND = EquipmentReview.Kind
# 12.3: el material típic de piscina; el de mar hi afegeix els escarpins.
POOL_SET = "Aletes Màscara Tub Neoprè Ploms Jaquet Regulador Ampolla".split()
SEA_ENTRIES = ("B1E", "B2E", "B3E", "RECICL", "NOCT")
SEA_OUTINGS = ("Immersió", "Sèniors", "Medi ambient")
RENTED = ("S12", "S21")
RENTAL_CENTRE = "Centre de busseig de Palamós (prova)"


def plan(year):
    year.at(demo_year.START, "09:00", create_centres, year)
    year.at(demo_year.START, "09:05", create_usage_rates, year)
    year.at(demo_year.START, "09:10", create_inventory, year)
    year.at(demo_year.START, "09:15", create_typical, year)
    plan_reviews(year)
    outings = {row["Codi"]: row for row in demo_year.table("10.1")}
    plan_lots(year, outings)
    plan_rentals(year, outings)
    for code, row in outings.items():
        if row["Nivell"] and row["Estat"] != "Cancel·lada":
            year.at(year.day(row["Dia"]) - 2 * DAY, "20:30", bring_own, year, code)
    # L'avís diari: un de sol, avui, perquè el responsable el trobi sense llegir (14.4).
    year.at("D", "07:00", tasks.review_notices, 0)


def create_centres(year):
    """Cada fila és una línia de tarifa; la d'un concepte que el centre ja té, la versió nova."""
    by = year.get("admin", "material-demo")
    types = {kind.name: kind for kind in EquipmentType.objects.all()}
    found, current = {}, {}
    for row in demo_year.table("3.4"):
        name, label = row["Centre"], row["Concepte"]
        if name not in found:
            found[name] = year.put("centre", name, centres.create_centre(by=by, name=name))
        starts = year.day(row["Vigent des de"])
        current[name, label] = centres.add_rate(
            found[name],
            label=label,
            equipment_type=types["Jaquet"] if label == FULL_SET else types.get(label),
            cost_cents=demo_year.cents(row["Cost"]),
            member_price_cents=demo_year.cents(row["Preu soci"]),
            non_member_price_cents=demo_year.cents(row["Preu no soci"]),
            valid_from=starts,
            note="Tarifa de prova.",
            by=by,
            replaces=current.get((name, label)),
            today=starts,  # la primera és d'abans de l'any de demostració
        )


def create_usage_rates(year):
    """El cost d'ús i el preu per al participant de cada tipus (3.8), sense encendre els càrrecs."""
    types = {kind.name: kind for kind in EquipmentType.objects.all()}
    version = {
        "valid_from": demo_year.START, "note": "Import de prova.",
        "by": year.get("admin", "tresorer-demo"),
    }  # fmt: skip
    for row in demo_year.table("3.8"):
        kind = types[row["Tipus"]]
        cost = demo_year.cents(row["Cost"])
        usage_rates.set_rate(kind, cost_per_day_cents=cost, **version)
        if row["Preu soci"]:
            usage_rates.set_price(
                kind, member_price_cents=demo_year.cents(row["Preu soci"]),
                non_member_price_cents=demo_year.cents(row["Preu no soci"]), **version,
            )  # fmt: skip


# --- Inventari, material típic i revisions (12.1 i 12.2) ----------------------------------------


def _day(written):
    return datetime.datetime.strptime(written[:10], "%d/%m/%Y").date()


def create_inventory(year):
    """Cada peça amb la data de la primera revisió de l'any; `review` hi posa la de la taula."""
    by = year.get("admin", "material-demo")
    types = {kind.name: kind for kind in EquipmentType.objects.all()}
    first_review = dict.fromkeys(TANKS, TANKS_ON) | dict.fromkeys(REGULATORS, REGULATORS_ON)
    for row in demo_year.table("12.1"):
        kind, code, size = types[row["Tipus"]], row["Codi"], row["Talla"]
        sized = kind.sizing == EquipmentType.Sizing.SIZE
        item = inventory.create_item(
            equipment_type=kind, by=by, code=code, size=size if sized else "",
            litres=int(row["Litres"]) if row["Litres"] else None,
            purchased_on=_day(row["Compra"]), purchase_cost_cents=demo_year.cents(row["Cost"]),
            next_review_on=_day(first_review[code]) if code in first_review else None,
            notes="" if sized or size == "única" else f"{size.capitalize()}.",
        )  # fmt: skip
        year.put("item", code, item)
        if retired := re.search("Donada de baixa: «(.+)»", row["Estat"]):
            inventory.change_status(item, EquipmentItem.Status.RETIRED, by=by, reason=retired[1])


def create_typical(year):
    """Dues llistes, i la de mar parteix de la de piscina. Per defecte, les tenen les fitxes i els
    tipus."""
    by = year.get("admin", "material-demo")
    types = {kind.name: kind for kind in EquipmentType.objects.all()}
    pool = lists.create_list("Piscina", by=by)
    for name in POOL_SET:
        lists.set_line(pool, types[name], 1, by=by)
    at_sea = lists.create_list("Mar", by=by, based_on=pool)
    lists.set_line(at_sea, types["Escarpins"], 1, by=by)
    lists.set_default(pool, by=by, catalogue_entry=year.get("entry", "BATEIG"))
    sea = [{"catalogue_entry": year.get("entry", code)} for code in SEA_ENTRIES]
    sea += [{"outing_type": year.get("outing_type", name)} for name in SEA_OUTINGS]
    for owner in sea:
        lists.set_default(at_sea, by=by, **owner)


def plan_reviews(year):
    workshop = next(r["Nom"] for r in demo_year.table("13.1") if "reguladors" in r["Nom"])
    service, visual = (KIND.REGULATOR_SERVICE, workshop), (KIND.VISUAL_INSPECTION, "")
    again, only_once = REGULATORS[:4], REGULATORS[4:]
    year.at(TANKS_ON, "17:00", review, year, TANKS, *visual)
    # Les que l'any següent hi tornen, a un any vista; la resta, amb la data de la taula 12.1.
    a_year = _day(REGULATORS_ON).replace(year=2026)
    year.at(REGULATORS_ON, "17:00", review, year, again, *service, cost=4500, following=a_year)
    year.at(REGULATORS_ON, "17:00", review, year, only_once, *service, cost=4500)
    year.at(AGAIN_ON, "17:00", review, year, again, *service)
    leak = "Pèrdua a la segona etapa"
    year.at(AGAIN_ON, "17:30", send_to_workshop, year, "REG-06", *service, notes=leak)
    year.at("01/12/2026", "17:00", send_to_workshop, year, "AMP-04", KIND.OTHER, "")


def review(year, codes, kind, provider, *, cost=None, following=None):
    """Una revisió apta, prevista i feta el mateix dia."""
    by, today = year.get("admin", "material-demo"), timezone.localdate()
    dates = {row["Codi"]: row["Propera revisió"] for row in demo_year.table("12.1")}
    for code in codes:
        row = reviews.schedule_review(
            year.get("item", code), kind=kind, due_on=today, provider=provider, by=by
        )
        reviews.close_review(
            row, done_on=today, result=EquipmentReview.Result.OK, cost_cents=cost, by=by,
            next_review_on=following or _day(dates[code]),
        )  # fmt: skip


def send_to_workshop(year, code, kind, provider, *, notes=""):
    by, today = year.get("admin", "material-demo"), timezone.localdate()
    row = reviews.schedule_review(
        year.get("item", code), kind=kind, due_on=today, provider=provider, notes=notes, by=by
    )
    reviews.send_review(row, sent_on=today, by=by)


# --- Lots, lloguers i equip propi (12.3) -------------------------------------------------------


def plan_lots(year, outings):
    lots = defaultdict(dict)  # activitat → {persona: peces}
    for row in demo_year.table("12.3"):
        lots[row["Activitat"]][row["Persona"].split()[0]] = row["Peces"].split(", ")
    for code, pieces in lots.items():
        if code in outings:
            day = year.day(outings[code]["Dia"])
            year.at(day, outings[code]["Hora"], lend, year, code, pieces)
            year.at(day, "18:00", take_back, year, code)
            continue
        for day, start, end, kind, _place in course_sessions(code):
            if kind != Session.Kind.THEORY:
                year.at(day, start, lend, year, code, pieces, year._moment(day, start))
                year.at(day, end, take_back, year, code)
    # La 132 té plaça a la S28 i a la S29. A la S29 no s'hi presenta i no es tanca: el material
    # que no ha tornat hi queda bé, i a la S28 no deixaria tancar-la.
    row = outings["S29"]
    year.at(row["Dia"], row["Hora"], lend, year, "S29", {"132": ["NEO-06", "ORD-02"]})


def lend(year, code, pieces, session_at=None):
    """Assigna i lliura el lot de cadascú. Qui falta a la sessió no el fa servir."""
    by, session = year.get("admin", "material-demo"), None
    if session_at:
        session = Session.objects.get(activity=year.get("activity", code), starts_at=session_at)
    today = timezone.localdate().strftime("%d/%m/%Y")
    for number, items in pieces.items():
        ref = f"{code}/{number}"
        move = handover.mark_not_used if today in ABSENT.get(ref, ()) else handover.deliver
        for item in items:
            row = assignments.assign_club(
                year.get("enrolment", ref), year.get("item", item), session=session, by=by
            )
            move(row, by=by)


def take_back(year, code):
    by = year.get("admin", "material-demo")
    for row in EquipmentAssignment.objects.filter(
        activity=year.get("activity", code), status=EquipmentAssignment.Status.DELIVERED
    ):
        handover.give_back(row, by=by)


def plan_rentals(year, outings):
    people = {row["Codi"]: row["Inscrits"] for row in demo_year.table("10.2")}
    for code in RENTED:
        day, first_two = year.day(outings[code]["Dia"]), re.findall(r"\d{3}", people[code])[:2]
        year.at(day - 3 * DAY, "10:00", rent, year, code, first_two)
        year.at(day, outings[code]["Hora"], hand_over_rented, year, code)
        year.at(day, "18:00", take_back, year, code)


def rent(year, code, numbers):
    """Equip complet al centre per a cadascú, i la llista ja enviada."""
    by, centre = year.get("admin", "material-demo"), year.get("centre", RENTAL_CENTRE)
    kind = EquipmentType.objects.get(name="Jaquet")
    for number in numbers:
        enrolment = year.get("enrolment", f"{code}/{number}")
        assignments.assign_rented(enrolment, kind, centre, by=by, note=FULL_SET)
    content = rentals.generate(year.get("activity", code), centre, by=by)
    rentals.mark_sent(content.rental_list, by=by)


def hand_over_rented(year, code):
    by = year.get("admin", "material-demo")
    for row in EquipmentAssignment.objects.filter(activity=year.get("activity", code)):
        handover.deliver(row, by=by)


def bring_own(year, code):
    """La resta de participants d'una immersió porten el seu equip."""
    borrowed = {r["Persona"].split()[0] for r in demo_year.table("12.3") if r["Activitat"] == code}
    if code in RENTED:
        people = {row["Codi"]: row["Inscrits"] for row in demo_year.table("10.2")}
        borrowed |= set(re.findall(r"\d{3}", people[code])[:2])
    borrowed = {year.get("person", number).pk for number in borrowed}
    activity = year.get("activity", code)
    own = {f"need_{kind.pk}": needs.OWN for kind, _quantity in typical.lines_for(activity)}
    for row in activity.enrolments.filter(status=Enrolment.Status.CONFIRMED):
        if row.person_id not in borrowed:
            needs.section_save(row, own)
