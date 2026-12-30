"""Els socis i els no socis de la cerca global (ENC-153, b; RN-M01-110), amb la consulta i l'abast
del seu llistat: P4 i P24. El correu, el telèfon i el document només s'hi busquen amb el permís que
els deixa veure. Una persona anonimitzada només surt per la referència sencera."""

from django.urls import reverse

from apps.core import page_titles, search
from apps.core.models import Person
from apps.core.permission_catalog import SCOPE_ALL
from apps.core.permissions import has_perm

from . import non_members, roster
from .models import Member
from .permissions import P3A, P4, P24, P25, READ

FILE = "administration:non_member_detail"


def find_members(account, permissions, words, limit):
    vis = roster.visibility_for(account, permissions)
    asked = {"q": words.text}
    exact = roster.filtered_members(
        asked, can_search_document=vis.identity, can_search_contact=vis.full
    )
    everyone = roster.filtered_members({}, can_search_document=False)
    found = search.with_similar(exact, everyone, "person__", words, limit)
    if not found:
        members = Member.objects.select_related("person", "type")
        found = members.filter(person__anonymous_ref=words.text.upper())
    return [
        search.Result(
            roster.title_of(member),
            reverse("administration:member_detail", args=[member.pk]),
            f"{member.type.name} · {member.get_status_display()}",
        )
        for member in found
    ]


def find_non_members(account, permissions, words, limit):
    people = non_members.people()
    exact = non_members.matching(
        people,
        words.text,
        contact=permissions.get(P25) == SCOPE_ALL,
        identity=has_perm(account, roster.IDENTITY, permissions=permissions),
    )
    everyone = people.filter(status=Person.Status.ACTIVE)
    order = ("last_name", "first_name", "pk")
    found = search.with_similar(exact.order_by(*order), everyone, "", words, limit)
    if not found:
        found = people.filter(anonymous_ref=words.text.upper())
    return [
        search.Result(
            str(person),
            reverse(FILE, args=[person.pk]),
            person.contact_email if person.status == Person.Status.ACTIVE else "",
        )
        for person in found
    ]


def _non_member_title(account, permissions, pk):
    person = non_members.people().filter(pk=pk).first()
    return person and non_members.visibility_for(account, person, permissions) and str(person)


def _join_title(account, permissions, pk):
    from .views.admin import _joins

    return _request_title(_joins(), pk)


def _change_title(account, permissions, pk):
    from .views.admin_requests import _requests

    return _request_title(_requests(), pk)


def _request_title(rows, pk):
    """«Alta · Nom», «Canvi de tipus · Nom» o «Baixa · Nom»; la consulta és la de la fitxa."""
    row = rows.filter(pk=pk).first()
    return row and f"{row.get_kind_display()} · {row.person}"


def register() -> None:
    from django.utils.translation import gettext_lazy as _

    listed, listed_others = (((P4, READ),),), (((P24, READ),),)
    search.register(
        search.Source(
            key="members",
            label=_("Socis"),
            icon="user",
            order=10,
            needs=listed,
            find=find_members,
            more="administration:members_list",
        )
    )
    search.register(
        search.Source(
            key="non_members",
            label=_("No socis"),
            icon="user",
            order=11,
            needs=listed_others,
            find=find_non_members,
            more="administration:non_members",
        )
    )
    page_titles.register("administration:member_detail", listed, roster.page_title, "user")
    # Sense P24, l'obre P25 per a qui és a les seves activitats (`visibility_for`).
    either = (*listed_others, ((P25, READ),))
    page_titles.register(FILE, either, _non_member_title, "user")
    requests = (((P3A, READ),),)
    page_titles.register("administration:join_request_detail", requests, _join_title, "id-card")
    page_titles.register("administration:member_request_detail", requests, _change_title, "id-card")
