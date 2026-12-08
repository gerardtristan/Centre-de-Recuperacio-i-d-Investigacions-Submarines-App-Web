"""Cerca del selector de persones (P-880 B, decisió 112; T-M02-61, T-M07-47): almenys 3 lletres o
un número de soci, com a màxim 10 persones, cadascuna només amb el nom i el número; mai una llista
sencera, mai una persona anonimitzada ni tècnica. Només dades inventades."""

import pytest
from django.urls import NoReverseMatch, reverse

from apps.activities.tests.helpers import a_member
from apps.core.models import Person
from apps.members import services

pytestmark = pytest.mark.django_db


def person(first, last="Cercable", **fields):
    fields.setdefault("origin", Person.Origin.IN_PERSON)
    return Person.objects.create(first_name=first, last_name=last, **fields)


@pytest.mark.parametrize("q", ["", "  ", "an", "a.b", "A1"])
def test_a_short_query_never_reaches_the_database(q, django_assert_num_queries):
    person("Anna")
    with django_assert_num_queries(0):
        found = services.search_people(q)
    assert found == {"q": q.strip(), "estat": "curt", "resultats": [], "mes": False}


def test_by_name_case_insensitive_only_name_and_number():
    anna = person("Anna", contact_email="anna@example.org", phone="600000000")
    found = services.search_people("ANNA cerc")
    assert found["estat"] == "ok" and found["mes"] is False
    assert found["resultats"] == [{"id": anna.pk, "nom": "Anna Cercable", "numero": ""}]


def test_by_member_number_exactly():
    member = a_member("Numerada", account=False)
    number = member.member.member_number
    person("Altra")
    found = services.search_people(str(number))
    assert found["resultats"] == [{"id": member.pk, "nom": "Numerada Prova", "numero": number}]
    assert services.search_people(str(number)[:-1])["estat"] == "buit"


def test_at_most_ten_and_the_eleventh_is_never_returned():
    for n in range(11):
        person("Repetida", f"Cognom{n:02}")
    found = services.search_people("repetida")
    assert len(found["resultats"]) == services.PEOPLE_SEARCH_LIMIT == 10
    assert found["mes"] is True
    assert "Repetida Cognom10" not in [r["nom"] for r in found["resultats"]]


def test_ten_matches_are_not_more():
    for n in range(10):
        person("Deu", f"Cognom{n:02}")
    assert services.search_people("deu cog")["mes"] is False


def test_never_an_anonymised_nor_a_technical_person():
    hidden = person("Amagada")
    Person.objects.filter(pk=hidden.pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-9999"
    )  # el pitjor cas
    person("Amagada", origin=Person.Origin.TECHNICAL)
    assert services.search_people("amagada") == {
        "q": "amagada", "estat": "buit", "resultats": [], "mes": False,
    }  # fmt: skip
    assert services.selectable_person(hidden.pk) is None


@pytest.mark.parametrize("pk", [None, "", "x", "999999999"])
def test_selectable_person_refuses_what_does_not_exist(pk):
    assert services.selectable_person(pk) is None


def test_selectable_person_accepts_an_active_person():
    anna = person("Anna")
    assert services.selectable_person(str(anna.pk)) == anna


# --- Revisió de la T-M02-61 i la T-M07-47 -------------------------------------------------------


def test_a_very_long_number_is_cut_and_never_a_500():
    found = services.search_people("9" * 5000)  # `int()` d'un text de més de 4300 xifres peta
    assert found["estat"] == "buit" and len(found["q"]) == services.PEOPLE_SEARCH_MAX_LENGTH


@pytest.mark.parametrize("q", ["ann_", "an%a", "an\\a"])
def test_wildcards_do_not_widen_the_search(q):
    person("Anna")
    assert services.search_people(q)["estat"] == "buit"


def test_the_web_has_no_search_until_its_upload_screen():
    """La cerca de la web es fa amb la pantalla de pujada (P-843): fins llavors, cap punt obert."""
    with pytest.raises(NoReverseMatch):
        reverse("administration:website_author_search")
