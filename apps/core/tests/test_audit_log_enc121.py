"""ENC-121 (c), decisió 134: el registre d'activitat amb el servei comú de llistats (ENC-120). El
número de cada prova és el del criteri. Cada compte només troba el que ja podia veure (M6, P20 o
AJ11). Només dades inventades."""

from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.core.models import AuditEntry, Person
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_audit_log import (  # noqa: F401 (fixtures)
    URL,
    actions_in,
    at,
    client_for,
    entry,
    grants_log,
    log,
    people,
)

pytestmark = pytest.mark.django_db
STATUS, TYPE, PROFILE = (
    "members.status_changed",
    "members.type_changed",
    "members.profile_changed",
)
LOGIN, ROLE, GRANT = "auth.login_succeeded", "roles.assigned", "grants.application_transitioned"


@pytest.fixture
def readers(people, grants_log):  # noqa: F811
    return {
        "m6": client_for(people["m6"]),
        "p20": client_for(people["p20"]),
        "aj11": client_for(grants_log),
    }


def search(client, text, **data):
    response = client.post(URL, {"ordre": "", "q": text, **data})
    assert response.status_code == 200
    return response


def visible(response):
    html = response.content.decode().replace(str(response.context["csrf_token"]), "")
    return html.replace(f'value="{response.context["listing"].text}"', "")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("estat del soci", [STATUS]),  # el nom que es llegeix, no la clau
        ("ESTÀT soci", [STATUS]),
        ("d’ajut", [GRANT]),  # l'apòstrof dels mòbils
        ("status_changed", []),
        ("Pau.p20", [TYPE]),
        ("tipus pau.p20", [TYPE]),  # cada paraula, a l'acció o al compte
        ("tipus marta.m6", []),
    ],
)
def test_1_search_by_the_action_and_the_account(readers, text, expected):
    assert actions_in(search(readers["m6"], text)) == expected


def test_1_dates_in_local_time(readers, people):  # noqa: F811
    entry("prova.nit", account=people["m6"], when=at(20, 0) + timedelta(minutes=1))
    entry("prova.vespre", account=people["m6"], when=at(20, 0) - timedelta(minutes=1))
    page = readers["m6"].get(URL, {"des_de": "2026-11-20", "fins_a": "2026-11-20"})
    assert actions_in(page) == ["prova.nit"]


@pytest.mark.parametrize(
    ("order", "expected"),
    [
        ("", [PROFILE, TYPE, STATUS]),
        ("data", [STATUS, TYPE, PROFILE]),
        ("accio", [STATUS, PROFILE, TYPE]),  # «Estat…», la que no té nom i «Tipus…»
        ("ip_address", [PROFILE, TYPE, STATUS]),
        ("new_value", [PROFILE, TYPE, STATUS]),
    ],
)
def test_1_order(readers, order, expected):
    assert actions_in(readers["p20"].get(URL, {"ordre": order})) == expected


def test_2_the_filters_go_with_the_search_and_the_text_stays_out_of_the_address(readers):
    data = {
        "ordre": "data", "q": "marta.m6", "action": STATUS, "target_type": "members.member",
        "target_id": "7", "des_de": "2026-11-01",
    }  # fmt: skip
    response = readers["m6"].post(URL, data, headers={"HX-Request": "true"})
    assert actions_in(response) == [STATUS]
    assert response["HX-Replace-Url"].startswith(f"{URL}?")
    for part in ("action=members.status_changed", "target_id=7", "des_de=2026-11-01", "ordre=data"):
        assert part in response["HX-Replace-Url"]
    assert "marta" not in str(response.headers).lower()
    assert "no-store" in response["Cache-Control"]
    # Un compte escrit a l'adreça no busca res.
    assert len(actions_in(readers["p20"].get(URL, {"q": "pau.p20", "account": "pau.p20"}))) == 3


@pytest.mark.parametrize(
    ("who", "inside", "outside"),
    [
        ("p20", {"marta.m6": [PROFILE, STATUS], "pau": [TYPE]}, ["rol", "entrada", "ajut", "ona"]),
        ("aj11", {"marta.m6": [GRANT]}, ["pau.p20", "estat del soci", "rol", "entrada"]),
    ],
)
def test_4_each_account_only_finds_what_it_could_already_see(readers, who, inside, outside):
    for text, expected in inside.items():
        assert actions_in(search(readers[who], text)) == expected
    nothing = search(readers[who], "zzzz")
    assert "0 entrades" in visible(nothing)
    for text in outside:
        found = search(readers[who], text)
        assert actions_in(found) == [], text
        assert visible(found) == visible(nothing), text  # ni el comptador ni els filtres


@pytest.mark.parametrize("who", ["m6", "p20"])
@pytest.mark.parametrize(
    "text", ["Carrer Inventat", "youth", "192.0.2.11", "Marta", "Roca", "Motiu inventat", "X-7741"]
)
def test_4_values_addresses_and_names_are_never_searched(readers, who, text):
    """Ni el valor amagat, ni la IP, ni el nom de la persona: amb cap permís («Marta» és també
    dins del compte marta.m6, que sí que surt a la fila)."""
    if text == "Marta":
        text = "Marta Sala"
    AuditEntry.objects.create(
        action=STATUS, actor_origin="proves", target_type="members.member", target_id="X-7741",
        reason="Motiu inventat",
    )  # fmt: skip
    found = search(readers[who], text)
    assert actions_in(found) == [] and visible(found) == visible(search(readers[who], "zzzz"))


def test_4_an_anonymised_person_is_not_found_by_name(readers, people):  # noqa: F811
    Person.objects.filter(pk=people["p20"].person_id).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0042"
    )
    for text in ("Roca", "Pau Roca"):
        found = search(readers["m6"], text)
        assert actions_in(found) == [] and "Pau Roca" not in visible(found)


def test_4_without_any_permission_a_search_is_not_found(people, log):  # noqa: F811
    client = client_for(people["none"])
    assert client.post(URL, {"ordre": "", "q": "estat"}).status_code == 404


def test_a_reader_with_an_empty_log_can_search_and_sort(people):  # noqa: F811
    client = client_for(people["p20"])  # cap entrada de socis: cap acció al filtre
    assert not AuditEntry.objects.filter(action__startswith="members.").exists()
    assert actions_in(search(client, "estat", ordre="accio")) == []


def test_the_number_of_queries_does_not_grow_with_the_rows(readers, people):  # noqa: F811
    def queries():
        with CaptureQueriesContext(connection) as captured:
            assert actions_in(search(readers["p20"], "estat"))
        return len(captured)

    queries()
    few = queries()
    for n in range(15):
        entry(STATUS, account=people["m6"], when=at(7), target=("members.member", str(n)))
    assert queries() == few
