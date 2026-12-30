"""Les llicències de la cerca global (ENC-153, c; RN-M01-110): LC4, amb la consulta del llistat. El
número federatiu només s'hi busca i hi surt amb C6, i el nom, amb P4. Porten a la fitxa de la
persona si el compte hi veu les llicències; si no, al llistat, amb el tipus triat."""

from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core import search
from apps.members import licences as records
from apps.members.permissions import P4, P24, READ

from . import listing
from .models import Licence

LIST = "administration:licences"


def find_licences(account, permissions, words, limit):
    named = P4 in permissions
    if not named and listing.DETAILS_FIELD not in permissions:
        return []
    found = listing.found(account, text=words.text, by_name=named)[:limit]
    return [
        search.Result(
            str(licence.person) if named else row.licence_type,
            _url(account, permissions, licence),
            " · ".join(
                str(part)
                for part in (
                    named and row.licence_type,
                    row.federation_number,
                    Licence.Display(row.status).label,
                )
                if part
            ),
        )
        for licence, row in zip(found, listing.rows(account, found), strict=True)
    ]


def _url(account, permissions, licence) -> str:
    if member := getattr(licence.person, "member", None):
        if P4 in permissions and records.can_view(account, permissions):
            return reverse("administration:member_detail", args=[member.pk])
    elif P24 in permissions:
        return reverse("administration:non_member_detail", args=[licence.person_id])
    return f"{reverse(LIST)}?tipus={licence.licence_type_id}"


def register() -> None:
    search.register(
        search.Source(
            key="licences",
            label=_("Llicències"),
            icon="id-card",
            order=35,
            needs=(((listing.LIST_PERMISSION, READ),),),
            find=find_licences,
            more=LIST,
        )
    )
