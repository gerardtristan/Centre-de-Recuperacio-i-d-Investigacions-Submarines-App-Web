"""Centres de busseig i tarifes del conjunt «any» (docs/guies/dades-demo-any.md, 3.4)."""

from apps.core import demo_year

from . import centres
from .models import EquipmentType

FULL_SET = "Equip complet"  # el tipus de la línia és el jaquet, com a `demo_data`


def plan(year):
    year.at(demo_year.START, "09:00", create_centres, year)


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
