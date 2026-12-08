"""Cerca del selector de persones (P-880 B, decisió 112; T-M02-61, T-M07-47): almenys 3 lletres o
un número de soci, com a màxim 10 persones, cadascuna només amb el nom i el número; mai una llista
sencera, mai una persona anonimitzada ni tècnica. Només dades inventades."""

import datetime

import pytest
from django.db import connection
from django.forms.models import model_to_dict
from django.test.utils import CaptureQueriesContext
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from apps.activities.tests.helpers import a_member
from apps.core.models import AuditEntry, Person, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import services
from apps.members import settings as member_settings
from apps.members.settings import PEOPLE_SEARCH_PER_HOUR

pytestmark = pytest.mark.django_db


@pytest.fixture
def searcher(make_admin):  # noqa: F811
    return make_admin("courses_manager")


def person(first, last="Cercable", **fields):
    fields.setdefault("origin", Person.Origin.IN_PERSON)
    return Person.objects.create(first_name=first, last_name=last, **fields)


@pytest.mark.parametrize("q", ["", "  ", "an", "a.b", "A1"])
def test_a_short_query_never_reaches_the_database(q, django_assert_num_queries, searcher):
    person("Anna")
    with django_assert_num_queries(0):
        found = services.search_people(q, account=searcher)
    assert found == {"q": q.strip(), "estat": "curt", "resultats": [], "mes": False}


def test_by_name_case_insensitive_only_name_and_number(searcher):
    anna = person("Anna", contact_email="anna@example.org", phone="600000000")
    found = services.search_people("ANNA cerc", account=searcher)
    assert found["estat"] == "ok" and found["mes"] is False
    assert found["resultats"] == [{"id": anna.pk, "nom": "Anna Cercable", "numero": ""}]


def test_by_member_number_exactly(searcher):
    member = a_member("Numerada", account=False)
    number = member.member.member_number
    person("Altra")
    found = services.search_people(str(number), account=searcher)
    assert found["resultats"] == [{"id": member.pk, "nom": "Numerada Prova", "numero": number}]
    assert services.search_people(str(number)[:-1], account=searcher)["estat"] == "buit"


def test_at_most_ten_and_the_eleventh_is_never_returned(searcher):
    for n in range(11):
        person("Repetida", f"Cognom{n:02}")
    found = services.search_people("repetida", account=searcher)
    assert len(found["resultats"]) == services.PEOPLE_SEARCH_LIMIT == 10
    assert found["mes"] is True
    assert "Repetida Cognom10" not in [r["nom"] for r in found["resultats"]]


def test_ten_matches_are_not_more(searcher):
    for n in range(10):
        person("Deu", f"Cognom{n:02}")
    assert services.search_people("deu cog", account=searcher)["mes"] is False


def test_never_an_anonymised_nor_a_technical_person(searcher):
    hidden = person("Amagada")
    Person.objects.filter(pk=hidden.pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-9999"
    )  # el pitjor cas
    person("Amagada", origin=Person.Origin.TECHNICAL)
    assert services.search_people("amagada", account=searcher) == {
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


def test_a_very_long_number_is_cut_and_never_a_500(searcher):
    found = services.search_people(
        "9" * 5000, account=searcher
    )  # `int()` d'un text de més de 4300 xifres peta
    assert found["estat"] == "buit" and len(found["q"]) == services.PEOPLE_SEARCH_MAX_LENGTH


@pytest.mark.parametrize("q", ["ann_", "an%a", "an\\a"])
def test_wildcards_do_not_widen_the_search(q, searcher):
    person("Anna")
    assert services.search_people(q, account=searcher)["estat"] == "buit"


def test_the_web_has_no_search_until_its_upload_screen():
    """La cerca de la web es fa amb la pantalla de pujada (P-843): fins llavors, cap punt obert."""
    with pytest.raises(NoReverseMatch):
        reverse("administration:website_author_search")


# --- T-M02-62 (P-895, decisió 113): límit per compte i hora i registre de cerques -------------


def searches(account):
    return AuditEntry.objects.filter(actor_account=account, action__startswith="members.people_")


def test_each_search_is_logged_with_the_count_and_never_the_text(searcher):
    person("Anna", "Secreta")
    services.search_people("anna secr", account=searcher)
    services.search_people("zzzz", account=searcher)
    services.search_people("an", account=searcher)  # «curt»: no consulta ningú, no compta
    entries = list(searches(searcher).order_by("pk"))
    assert [(e.action, e.details) for e in entries] == [
        (services.PEOPLE_SEARCHED, {"results": 1}),
        (services.PEOPLE_SEARCHED, {"results": 0}),
    ]
    stored = repr([model_to_dict(e) for e in entries]).lower()
    assert "anna" not in stored and "secr" not in stored and "zzzz" not in stored


def test_over_the_limit_massa_no_people_and_logged(searcher):
    Setting.objects.filter(key=PEOPLE_SEARCH_PER_HOUR).update(initial_value=2)
    person("Anna")
    for _ in range(2):
        assert services.search_people("anna", account=searcher)["estat"] == "ok"
    with CaptureQueriesContext(connection) as queries:
        found = services.search_people("anna", account=searcher)
    assert found == {"q": "anna", "estat": "massa", "resultats": [], "mes": False}
    assert not [q for q in queries.captured_queries if 'FROM "core_person"' in q["sql"]]
    assert searches(searcher).filter(action=services.PEOPLE_SEARCH_REFUSED).count() == 1
    # Un altre compte no hi queda afectat
    assert services.search_people("anna", account=a_member("Altre"))["estat"] == "ok"


def test_refused_searches_do_not_extend_the_block_and_it_resets_after_an_hour(
    searcher, monkeypatch
):
    Setting.objects.filter(key=PEOPLE_SEARCH_PER_HOUR).update(initial_value=1)
    person("Anna")
    services.search_people("anna", account=searcher)
    for _ in range(3):
        assert services.search_people("anna", account=searcher)["estat"] == "massa"
    later = timezone.now() + datetime.timedelta(hours=1, seconds=1)
    monkeypatch.setattr(services.timezone, "now", lambda: later)
    assert services.search_people("anna", account=searcher)["estat"] == "ok"


def test_the_limit_is_the_setting_default_30(searcher):
    assert member_settings.people_search_per_hour() == 30
