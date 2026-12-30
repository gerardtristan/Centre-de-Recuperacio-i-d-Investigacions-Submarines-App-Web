"""Els moviments de la cerca global (ENC-153, b; RN-M01-110): T1, amb la consulta del llistat i, per
a la referència del proveïdor, T9. Un moviment no té fitxa: porta al llistat, amb el seu compte i
el seu dia. Cap nom de persona (RNF-T4)."""

from urllib.parse import urlencode

from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core import search
from apps.members.permissions import READ


def find_movements(account, permissions, words, limit):
    from .views import EXPORT, _filtered, _signed

    rows = _filtered({"q": words.text}, can_export=EXPORT in permissions)
    page = reverse("administration:treasury_movements")
    found = []
    for movement in rows.select_related("account").order_by("-value_date", "-pk")[:limit]:
        day = movement.value_date
        where = urlencode({"des_de": day, "fins_a": day, "account": movement.account_id})
        detail = f"{_signed(movement)} · {day:%d/%m/%Y} · {movement.account.name}"
        found.append(search.Result(movement.concept, f"{page}?{where}", detail))
    return found


def register() -> None:
    search.register(
        search.Source(
            key="movements",
            label=_("Moviments"),
            icon="coins",
            order=32,
            needs=((("treasury.view", READ),),),  # T1
            find=find_movements,
            more="administration:treasury_movements",
        )
    )
