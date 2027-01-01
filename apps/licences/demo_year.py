"""Llicències del conjunt «any» (docs/guies/dades-demo-any.md): tipus i preus (3.7)."""

from apps.core import business_settings, demo_year

from . import prices
from .models import LicenceType

INCLUDED = "Aficionat (any natural)"  # la dels cursos B1E (9 i 3.6)


def plan(year):
    for row in demo_year.table("3.7"):
        year.at(row["Introduït"], "08:20", set_price, year, row)
    year.at(demo_year.START, "08:35", choose_first_licence, year)


def set_price(year, row):
    """Els tipus són dades inicials de l'app (decisió 123); aquí n'entren els preus."""
    kind = LicenceType.objects.get(name=row["Tipus"])
    year.put("licence_type", kind.name, kind)
    prices.add_price(
        kind,
        federation_cost_cents=demo_year.cents(row["Cost federació"]),
        non_member_surcharge_cents=demo_year.cents(row["Recàrrec no soci"]),
        valid_from=year.day(row["Vigent des de"]),
        note="Preu de prova: el cost real de la federació encara no se sap.",
        actor=year.get("admin", "admin-demo"),
    )


def choose_first_licence(year):
    by = year.get("admin", "tresorer-demo")
    business_settings.change("licences.first_licence_type", INCLUDED, by)
