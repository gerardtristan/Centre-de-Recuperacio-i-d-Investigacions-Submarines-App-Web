"""ENC-153 (b, 1; RN-M01-110): els socis i els no socis de la cerca global. El document, el telèfon
i el correu, amb el seu permís i sense: ni s'hi busca ni surten. Només dades inventades."""

from datetime import date

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.activities.models import Activity
from apps.activities.tests.helpers import outing_data
from apps.core.models import Person, RolePermission
from apps.core.tests.test_search_permissions import (  # noqa: F401 (fixtures)
    URL,
    R,
    admin_client,
    give,
    group_of,
    member,
    recent,
    results,
    world,
)
from apps.equipment.models import EquipmentItem
from apps.licences.models import Licence
from apps.members.models import Member, MemberRequest, MembershipType
from apps.payments.tests.test_payments_list import fee, in_progress

pytestmark = pytest.mark.django_db
P4, P24, P25, C2 = (
    "members.list", "members.non_members.view", "members.users.contact", "members.field.identity",
)  # fmt: skip


@pytest.fixture
def search_as(make_admin, world):  # noqa: F811
    """Els resultats d'una font, amb només aquests permisos."""
    client = admin_client(make_admin(R.SHOP_MANAGER))

    def ask(key, text, *codes):
        give(R.SHOP_MANAGER, *codes)
        group = group_of(client, key, text)
        return [(r.title, r.detail, r.url) for r in group["results"]] if group else []

    return ask


def minimal(code=P4):
    """P4 amb «dades mínimes», com el tresorer."""
    RolePermission.objects.filter(role__code=R.SHOP_MANAGER, permission_code=code).update(
        scope="read_minimal"
    )


# --- Persones -------------------------------------------------------------------------------------


def test_a_member_by_name_and_number(search_as, world):  # noqa: F811
    url = reverse("administration:member_detail", args=[world.member.pk])
    for text in ("aina", "INVENTADA, Aina", "42", "ínventada"):
        [(title, detail, where)] = search_as("members", text, P4)
        assert (title, where) == ("Soci 0042 · Aina Inventada", url), text
        assert detail.endswith("Actiu") and "@" not in detail
    assert search_as("members", "pol", P4) == []  # el no soci, a la seva font


CONTACT = ["aina.correu", "600111222", "600 11 12 22", "+34 600-111-222", "11222"]


@pytest.mark.parametrize("text", CONTACT)
def test_the_email_and_the_phone_of_a_member_need_the_whole_p4(make_admin, world, text):  # noqa: F811
    client = admin_client(make_admin(R.SHOP_MANAGER))
    give(R.SHOP_MANAGER, P4)
    assert group_of(client, "members", text)
    minimal()
    assert results(client, text) == []
    assert group_of(client, "members", "aina")


def test_the_document_needs_c2_and_is_never_shown(search_as):
    for text in ("PROVA0042", "prova-0042"):
        assert search_as("members", text, P4) == []
        assert len(search_as("members", text, P4, C2)) == 1
    assert "PROVA" not in str(search_as("members", "aina", P4, C2))
    assert search_as("members", "PROVA004", P4, C2) == []  # sencer, com al llistat
    assert search_as("non_members", "PROVA0099", P24) == []
    assert len(search_as("non_members", "PROVA0099", P24, C2)) == 1


def test_a_non_member_and_the_phone_with_p25(search_as, world):  # noqa: F811
    url = reverse("administration:non_member_detail", args=[world.guest.pk])
    for text in ("pol inventat", "pol.correu"):
        assert search_as("non_members", text, P24) == [
            ("Pol Inventat", "pol.correu@example.org", url)
        ]
    for text in ("600333444", "935556677"):  # el fix es desa amb espais
        assert search_as("non_members", text, P24) == []
        [(title, detail, _url)] = search_as("non_members", text, P24, P25)
        assert title == "Pol Inventat" and "600" not in detail
    assert search_as("non_members", "aina", P24) == []


def test_an_anonymised_person_is_only_found_by_the_whole_reference(search_as, world):  # noqa: F811
    for person, ref in ((world.member.person, "A-0777"), (world.guest, "A-0778")):
        Person.objects.filter(pk=person.pk).update(status="anonymised", anonymous_ref=ref)
    every = (P4, P24, P25, C2)
    for text in ("aina", "ainna", "42", "aina.correu", "600111222", "PROVA0042", "A-077", "777"):
        assert search_as("members", text, *every) == [], text
    for text in ("pol", "inventat", "pol.correu", "600333444", "PROVA0099"):
        assert search_as("non_members", text, *every) == [], text
    [(title, _detail, _url)] = search_as("members", "a-0777", *every)
    assert title == "A-0777"
    [(title, detail, _url)] = search_as("non_members", "A-0778", *every)
    assert (title, detail) == ("A-0778", "")


# --- Noms semblants -------------------------------------------------------------------------------


@pytest.fixture
def names(make_person):
    kind = MembershipType.objects.get(code="full")
    people = [
        ("Marta", "Gràcia Vidal"), ("Joan", "García Puig"), ("Pere", "Martí Soler"),
        ("Núria", "Ferrer Casals"), ("Biel", "Roca Grau"), ("Laia", "Vila Garriga"),
    ]  # fmt: skip
    for number, (first, last) in enumerate(people, start=101):
        Member.objects.create(
            person=make_person(first, last), type=kind, member_number=number,
            joined_on=date(2026, 1, 10), status=Member.Status.ACTIVE,
        )  # fmt: skip


def found_names(search_as, text):
    return [title.partition(" · ")[2] for title, _d, _u in search_as("members", text, P4)]


def test_garcia_and_gracia_find_each_other_and_the_exact_one_goes_first(search_as, names):
    joan, marta = "Joan García Puig", "Marta Gràcia Vidal"
    assert found_names(search_as, "garcia") == [joan, marta]
    assert found_names(search_as, "Gracia") == [marta, joan]
    assert found_names(search_as, "joan gracia") == [joan]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ferer", "Núria Ferrer Casals"),
        ("nuira", "Núria Ferrer Casals"),
        ("Martin", "Pere Martí Soler"),
        ("gra", "Marta Gràcia Vidal"),
        ("zirconi", None),
    ],
)
def test_what_is_similar_and_what_is_not(search_as, names, text, expected):
    found = found_names(search_as, text)
    assert (found[:1] == [expected]) if expected else found == []


def test_the_similarity_is_never_for_an_email_a_phone_or_a_document(search_as):
    for text in ("aina.corrue", "600111223", "PROVA0043", "PROVA"):
        assert search_as("members", text, P4, P25, C2) == [], text


# --- Els títols de les fitxes ---------------------------------------------------------------------


def test_the_title_of_the_file_of_a_non_member_needs_p24(make_admin, world):  # noqa: F811
    client = admin_client(make_admin(R.SHOP_MANAGER))
    url, gone = (
        reverse("administration:non_member_detail", args=[pk]) for pk in (world.guest.pk, 10**9)
    )
    give(R.SHOP_MANAGER, P24)
    assert recent(client, url, gone) == [("Pol Inventat", url)]
    give(R.SHOP_MANAGER, P4)
    assert recent(client, url) == []


def test_the_title_of_a_request_needs_p3a_and_the_right_screen(make_admin, world):  # noqa: F811
    client = admin_client(make_admin(R.SHOP_MANAGER))
    kind = MembershipType.objects.get(code="full")
    asked = {
        "join": MemberRequest.objects.create(
            kind="join", person=world.guest, requested_type=kind, channel="web"
        ),
        "change_type": MemberRequest.objects.create(
            kind="change_type", person=world.member.person, member=world.member,
            requested_type=kind, channel="web",
        ),
    }  # fmt: skip
    joining, changing = asked["join"].pk, asked["change_type"].pk
    joins, changes = "administration:join_request_detail", "administration:member_request_detail"
    good = [reverse(joins, args=[joining]), reverse(changes, args=[changing])]
    crossed = [reverse(joins, args=[changing]), reverse(changes, args=[joining])]
    give(R.SHOP_MANAGER, "members.requests.view")
    assert recent(client, *good, *crossed) == [
        ("Alta · Pol Inventat", good[0]),
        ("Canvi de tipus · Aina Inventada", good[1]),
    ]
    assert [client.get(url).status_code for url in [*good, *crossed]] == [200, 200, 404, 404]
    give(R.SHOP_MANAGER, P4)
    assert recent(client, *good) == []


def test_the_title_of_a_non_member_with_p25_only_in_the_own_activities(make_admin, world):  # noqa: F811
    manager = make_admin(R.SHOP_MANAGER)
    give(R.SHOP_MANAGER, P25)
    client = admin_client(manager)
    url = reverse("administration:non_member_detail", args=[world.guest.pk])
    assert recent(client, url) == []
    Activity.objects.filter(pk=world.outing.pk).update(responsible=manager.person)
    assert recent(client, url) == [("Pol Inventat", url)]


# --- Les consultes no creixen amb les files -------------------------------------------------------


def test_the_number_of_queries_does_not_grow_with_the_rows(make_admin, world, make_person):  # noqa: F811
    client = admin_client(make_admin(R.ADMINISTRATOR))
    kind = MembershipType.objects.get(code="full")

    def add(first, last):
        for number in range(first, last):
            person = make_person("Repetida", f"Massa {number}")
            Member.objects.create(
                person=person, type=kind, member_number=number, joined_on=date(2026, 1, 10),
                status=Member.Status.ACTIVE,
            )  # fmt: skip
            in_progress(fee(person, f"Quota repetida {number}"))
            fee(person, f"Altra repetida {number}")
            make_person("Repetida", f"Convidada {number}")
            Activity.objects.create(**outing_data(world.outing.place, title=f"Repetida {number}"))
            licence = Licence.objects.get(pk=world.licence.pk)
            licence.pk, licence.person, licence.federation_number = None, person, str(number)
            licence.save()
            EquipmentItem.objects.create(code=f"REPETIDA-{number}", type=world.item.type)

    def queries():
        with CaptureQueriesContext(connection) as captured:
            response = client.post(URL, {"q": "repetida"})
        return len(captured), sum(len(g["results"]) for g in response.context["groups"])

    queries()  # la primera omple les memòries cau dels ajustos
    add(1000, 1001)
    few, rows = queries()
    add(1001, 1010)
    many, more_rows = queries()
    assert more_rows > rows and many <= few
