"""El material de la cerca global (ENC-153, c; RN-M01-110), cada cosa amb el permís de la seva
pantalla: les peces, pel codi o el tipus (MT3); els tipus (MT8 o l'apartat «Material» dels ajustos)
i els centres de busseig (MT8), pel nom. Cap import."""

from django.urls import reverse
from django.utils.translation import gettext as _now
from django.utils.translation import gettext_lazy as _

from apps.core import page_titles, search
from apps.core.listing import matches
from apps.core.permissions import has_perm
from apps.members.permissions import READ, WRITE

from . import inventory, usage_rates
from .access import INVENTORY, TYPES
from .models import DiveCentre, EquipmentItem, EquipmentType

ITEM, ITEMS = "administration:equipment_item", "administration:equipment_inventory"
TYPE, TYPE_LIST = "administration:equipment_type", "administration:equipment_types"
CENTRE, CENTRES = "administration:equipment_centre", "administration:equipment_centres"


def _off(row) -> str:
    return "" if row.active else _now("Desactivat")


def _status(item) -> str:
    """Com al llistat: una peça lliurada és «En ús»."""
    if item.in_use and item.status == EquipmentItem.Status.AVAILABLE:
        return _now("En ús")
    return item.get_status_display()


def _item_name(item) -> str:
    return f"{item.code} · {item.type.name}"


def find_items(account, permissions, words, limit):
    return [
        search.Result(_item_name(item), reverse(ITEM, args=[item.pk]), _status(item))
        for item in inventory.listed(words.text)[:limit]
    ]


def find_types(account, permissions, words, limit):
    can_open = has_perm(account, TYPES, write=True, permissions=permissions)
    return [
        search.Result(
            kind.name, reverse(TYPE, args=[kind.pk]) if can_open else reverse(TYPE_LIST), _off(kind)
        )
        for kind in EquipmentType.objects.filter(matches(words.text, "name"))[:limit]
    ]


def find_centres(account, permissions, words, limit):
    return [
        search.Result(centre.name, reverse(CENTRE, args=[centre.pk]), _off(centre))
        for centre in DiveCentre.objects.filter(matches(words.text, "name"))[:limit]
    ]


def _item_title(account, permissions, item_id):
    item = EquipmentItem.objects.select_related("type").filter(pk=item_id).first()
    return item and _item_name(item)


def _type_title(account, permissions, type_id):
    return EquipmentType.objects.filter(pk=type_id).values_list("name", flat=True).first()


def _centre_title(account, permissions, centre_id):
    return DiveCentre.objects.filter(pk=centre_id).values_list("name", flat=True).first()


def register() -> None:
    items, centres = (((INVENTORY, READ),),), (((TYPES, READ),),)
    types = (*centres, ((f"settings.section.{usage_rates.SECTION}", READ),))
    for source in (
        ("equipment_items", _("Material"), "sliders-horizontal", 40, items, find_items, ITEMS),
        ("equipment_types", _("Tipus de material"), "list", 41, types, find_types, TYPE_LIST),
        ("dive_centres", _("Centres de busseig"), "map-pin", 42, centres, find_centres, CENTRES),
    ):
        search.register(search.Source(*source))
    page_titles.register(ITEM, items, _item_title, "sliders-horizontal")
    page_titles.register(TYPE, (((TYPES, WRITE),),), _type_title, "list")
    page_titles.register(CENTRE, centres, _centre_title, "map-pin")
