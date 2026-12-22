"""Llicències del conjunt «any» (docs/guies/dades-demo-any.md): tipus i preus (3.7)."""

from apps.core import business_settings, demo_year

from . import prices
from .models import LicenceType

INCLUDED = "Aficionat (any natural)"  # la dels cursos B1E (9 i 3.6)


def plan(year):
    year.at(demo_year.START, "08:20", set_prices, year)
    year.at(demo_year.START, "08:35", choose_first_licence, year)


def set_prices(year):
    """Els tipus són dades inicials de l'app (decisió 123); aquí n'entren els preus."""
    admin = year.get("admin", "admin-demo")
    for row in demo_year.table("3.7"):
        kind = LicenceType.objects.get(name=row["Tipus"])
        year.put("licence_type", kind.name, kind)
        surcharge = row["Recàrrec no soci"].split(" (")[0]
        prices.add_price(
            kind,
            federation_cost_cents=demo_year.cents(row["Cost federació"]),
            non_member_surcharge_cents=demo_year.cents(surcharge),
            valid_from=demo_year.START,
            note="Preu de prova: el cost real de la federació encara no se sap.",
            actor=admin,
        )


def choose_first_licence(year):
    by = year.get("admin", "tresorer-demo")
    business_settings.change("licences.first_licence_type", INCLUDED, by)
