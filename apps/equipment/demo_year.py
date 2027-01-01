"""Centres, tarifes, inventari, revisions i llistes del conjunt «any»
(docs/guies/dades-demo-any-material.md, 3.4, 3.8, 12.1, 12.2 i 12.4). Els lots, els lloguers i el
que porta cadascú, a `demo_year_use`."""

import re

from apps.core import demo_year

from . import (
    centre_prices,
    centres,
    demo_year_use,
    imports,
    inventory,
    kinds,
    lists,
    places,
    reviews,
    tasks,
    usage_rates,
)
from .models import EquipmentItem, EquipmentReview, EquipmentType

KEEPER = "material-demo"
FULL_SET = "Equip complet"  # el tipus de la línia és el jaquet, com a `demo_data`
NOTE = "Tarifa de prova."
FROM_FILE = "Fitxer del "


def plan(year):
    plan_centres(year)
    for row in demo_year.table("3.8"):
        year.at(row["Introduït"], "09:20", set_usage_rate, year, row)
    plan_inventory(year)
    year.at(demo_year.START, "09:25", create_lists, year)
    for row in demo_year.table("12.4"):
        if row["Arxivada"]:
            year.at(row["Arxivada"], "17:00", archive_list, year, row["Llista"])
    for row in demo_year.table("12.2"):
        plan_review(year, row)
    demo_year_use.plan(year)
    # L'avís diari: un de sol, avui, perquè el responsable el trobi sense llegir (14.4).
    year.at("D", "07:00", tasks.review_notices, 0)


def keeper(year):
    return year.get("admin", KEEPER)


def type_named(name) -> EquipmentType:
    return EquipmentType.objects.get(name="Jaquet" if name == FULL_SET else name)


def _cents(written):
    return demo_year.cents(written) if written else None


# --- Centres (3.4) -----------------------------------------------------------------------------


def plan_centres(year):
    rates, details, prices, usual = demo_year.tables("3.4")
    for row in details:
        year.at(demo_year.START, "09:00", create_centre, year, row)
        if row["Desactivat"]:
            year.at(row["Desactivat"], "17:00", close_centre, year, row["Centre"])
    for row in rates:
        year.at(row["Introduïda"], "09:05", add_rate, year, row)
        if row["Retirada"]:
            year.at(row["Retirada"], "17:00", retire_rate, year, row)
    for row in prices:
        year.at(row["Introduït"], "09:07", set_centre_price, year, row)
    year.at(demo_year.START, "09:30", choose_usual_centres, year, usual)


def create_centre(year, row):
    centre = centres.create_centre(
        by=keeper(year), name=row["Centre"], address=row["Adreça"], contact_email=row["Correu"],
        contact_phone=row["Telèfon"].replace(" ", ""),
    )  # fmt: skip
    year.put("centre", row["Centre"], centre)


def close_centre(year, name):
    centres.update_centre(year.get("centre", name), by=keeper(year), active=False)


def _current_rate(centre, label):
    return centre.rates.filter(label=label, superseded_by=None).first()


def add_rate(year, row):
    """La d'un concepte que el centre ja té n'és la versió nova."""
    centre, label = year.get("centre", row["Centre"]), row["Concepte"]
    found = EquipmentType.objects.filter(name="Jaquet" if label == FULL_SET else label)
    centres.add_rate(
        centre, label=label, equipment_type=found.first(), cost_cents=_cents(row["Cost"]),
        member_price_cents=_cents(row["Preu soci"]),
        non_member_price_cents=_cents(row["Preu no soci"]),
        valid_from=year.day(row["Vigent des de"]), note=NOTE, by=keeper(year),
        replaces=_current_rate(centre, label),
    )  # fmt: skip


def retire_rate(year, row):
    day, reason = re.fullmatch(r"(\S+): «(.+)»", row["Retirada"]).groups()
    rate = _current_rate(year.get("centre", row["Centre"]), row["Concepte"])
    centres.retire_rate(rate, retired_on=year.day(day), note=reason, by=keeper(year))


def set_centre_price(year, row):
    price = _cents(row["Preu"])
    centre_prices.set_price(
        year.get("centre", row["Centre"]), price_member_cents=price, price_non_member_cents=price,
        valid_from=year.day(row["Vigent des de"]), note=NOTE, by=year.get("admin", "cursos-demo"),
    )  # fmt: skip


def choose_usual_centres(year, rows):
    by = year.get("admin", "cursos-demo")
    for row in rows:
        place, centre = year.get("place", row["Lloc"]), year.get("centre", row["Centre"])
        places.set_usual_centre(place, centre, by=by)


# --- Cost i preu d'ús (3.8) --------------------------------------------------------------------


def set_usage_rate(year, row):
    """Sense encendre els càrrecs."""
    kind = type_named(row["Tipus"])
    version = {
        "valid_from": year.day(row["Vigent des de"]), "note": "Import de prova.",
        "by": year.get("admin", "tresorer-demo"),
    }  # fmt: skip
    usage_rates.set_rate(kind, cost_per_day_cents=_cents(row["Cost"]), **version)
    if row["Preu soci"]:
        usage_rates.set_price(
            kind, member_price_cents=_cents(row["Preu soci"]),
            non_member_price_cents=_cents(row["Preu no soci"]), **version,
        )  # fmt: skip


# --- Inventari (12.1) --------------------------------------------------------------------------


def plan_inventory(year):
    pieces, new_types, wrong = demo_year.tables("12.1")
    for row in new_types:
        year.at(row["Dia"], "09:10", create_type, year, row)
    files = {}
    for row in pieces:
        if row["Entra"].startswith(FROM_FILE):
            files.setdefault(row["Entra"], []).append(row)
        else:
            year.at(row["Entra"], "09:15", create_item, year, row)
        if retired := re.match(r"Donada de baixa el (\S+): «(.+)»", row["Estat"]):
            year.at(retired[1], "18:00", retire, year, row["Codi"], retired[2])
    for written, rows in files.items():
        year.at(written, "17:00", load_file, year, [_file_line(row) for row in rows])
    day, reason = wrong[0]["Dia"], re.search(r"d'una estona: «(.+?)»", demo_year.text("12.1"))[1]
    year.at(day, "17:00", load_file, year, [list(row.values())[:5] for row in wrong])
    year.at(day, "17:20", undo_file, year, reason)


def create_type(year, row):
    sizing = next(s for s in EquipmentType.Sizing if s.label == row["Mida"])
    kinds.create_type(
        by=keeper(year), name=row["Tipus"], sizing=sizing,
        requires_review=row["Demana revisió"] == "Sí",
    )  # fmt: skip


def create_item(year, row):
    kind, size = type_named(row["Tipus"]), row["Talla"]
    sized = kind.sizing == EquipmentType.Sizing.SIZE
    item = inventory.create_item(
        equipment_type=kind, by=keeper(year), code=row["Codi"], size=size if sized else "",
        litres=int(row["Litres"]) if row["Litres"] else None,
        purchased_on=year.day(row["Compra"]), purchase_cost_cents=_cents(row["Cost"]),
        next_review_on=year.day(row["Primera revisió"]) if row["Primera revisió"] else None,
        notes="" if sized or size == "única" else f"{size.capitalize()}.",
    )  # fmt: skip
    year.put("item", row["Codi"], item)


def retire(year, code, reason):
    retired = EquipmentItem.Status.RETIRED
    inventory.change_status(year.get("item", code), retired, by=keeper(year), reason=reason)


def _file_line(row) -> list[str]:
    measure = row["Litres"] or ("" if row["Talla"] == "única" else row["Talla"])
    return [row["Codi"], row["Tipus"], measure, row["Compra"], row["Primera revisió"]]


def load_file(year, lines):
    head = ["Codi", "Tipus", "Talla o litres", "Data de compra", "Propera revisió"]
    data = "\n".join(";".join(line) for line in [head, *lines]).encode()
    by = keeper(year)
    imports.confirm(imports.preview(data, by=by)["token"], by=by)
    for item in EquipmentItem.objects.filter(code__in=[line[0] for line in lines]):
        year.put("item", item.code, item)


def undo_file(year, reason):
    imports.undo(imports.batches().first(), by=keeper(year), reason=reason)


# --- Revisions (12.2) --------------------------------------------------------------------------


def plan_review(year, row):
    """Enviada i, si ja ha tornat, tancada; sense «Enviada», només prevista."""
    codes = row["Peces"].split(", ")
    if booked := re.search(r"Hora demanada el (\S+) per al (\S+)", row["Nota"]):
        year.at(booked[1], "17:00", schedule, year, codes, row, year.day(booked[2]))
        return
    sent = year.day(row["Enviada"])
    year.at(sent, "17:00", send, year, codes, row, sent)
    if row["Feta"]:
        year.at(row["Feta"], "17:30", close, year, codes, row)


def schedule(year, codes, row, due_on):
    kind = next(k for k in EquipmentReview.Kind if k.label == row["Mena"])
    regulators = kind == EquipmentReview.Kind.REGULATOR_SERVICE
    workshops = (r["Nom"] for r in demo_year.table("13.1") if "reguladors" in r["Nom"])
    provider = next(workshops) if regulators else ""
    return [
        reviews.schedule_review(
            year.get("item", code), kind=kind, due_on=due_on, provider=provider, notes=row["Nota"],
            by=keeper(year),
        )
        for code in codes
    ]  # fmt: skip


def send(year, codes, row, sent_on):
    for review in schedule(year, codes, row, sent_on):
        reviews.send_review(review, sent_on=sent_on, by=keeper(year))


def close(year, codes, row):
    result = next(r for r in EquipmentReview.Result if r.label == row["Resultat"])
    for code in codes:
        reviews.close_review(
            year.get("item", code).reviews.get(done_on=None), done_on=year.day(row["Feta"]),
            result=result, cost_cents=_cents(row["Cost"]), by=keeper(year),
            next_review_on=year.day(row["Propera"]) if row["Propera"] else None,
        )  # fmt: skip


# --- Llistes (12.4) ----------------------------------------------------------------------------


def create_lists(year):
    """Cadascuna, amb el que hi afegeix a la llista d'on parteix i qui la fa servir per defecte."""
    by, found = keeper(year), {}
    for row in demo_year.table("12.4"):
        made = found[row["Llista"]] = lists.create_list(
            row["Llista"], by=by, based_on=found.get(row["Parteix de"])
        )
        for column, required in (("Obligatori", True), ("Opcional", False)):
            for name in filter(None, row[column].split(", ")):
                add_line(made, name, by=by, required=required)
        for code in filter(None, row["Fitxes"].split(", ")):
            lists.set_default(made, by=by, catalogue_entry=year.get("entry", code))
        for name in filter(None, row["Tipus de sortida"].split(", ")):
            lists.set_default(made, by=by, outing_type=year.get("outing_type", name))
    for made in found.values():
        year.put("equipment_list", made.name, made)


def add_line(made, name, *, by, required):
    lists.set_line(made, type_named(name), 1, by=by, is_required=required)


def archive_list(year, name):
    lists.set_active(year.get("equipment_list", name), False, by=keeper(year))
