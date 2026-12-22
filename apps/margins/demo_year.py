"""Períodes del conjunt «any» (docs/guies/dades-demo-any.md, 13.6): un per mes, que és la durada
d'inici de l'app (VC-32). Els de 2025 es tanquen el 31/01/2026; els de 2026 queden oberts."""

import datetime

from apps.core import demo_year
from apps.treasury.demo_year import months

from . import period_closing
from .models import Period

TREASURER = "tresorer-demo"
YEAR_END = datetime.date(2025, 12, 31)


def plan(year):
    for first, _last in months(year):
        year.at(first, "09:15", open_period, year)
    year.at("31/01/2026", demo_year.DEFAULT_TIME, close_2025, year)


def open_period(year):
    period_closing.create_next(by=year.get("admin", TREASURER), starts_on=demo_year.START)


def close_2025(year):
    """Sense cap excepció: si en faltés alguna cosa, el fet falla i diu què."""
    for period in Period.objects.filter(ends_on__lte=YEAR_END).order_by("starts_on"):
        period_closing.close(period, by=year.get("admin", TREASURER))
