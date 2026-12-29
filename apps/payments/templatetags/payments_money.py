"""Imports en cèntims a les plantilles de pagaments: «120,00 €» (`charges.euros`)."""

from django import template

from apps.core.charges import euros as _euros
from apps.core.money import price

register = template.Library()
register.filter("euros", _euros)
register.filter("preu", price)  # 0 € és «Gratuït»
