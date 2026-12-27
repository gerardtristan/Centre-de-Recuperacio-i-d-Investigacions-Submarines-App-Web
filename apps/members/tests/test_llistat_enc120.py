"""ENC-120 (decisió 134): el servei comú de llistats, al llistat de socis. Cerca sense accents i per
POST, dates, ordre i pàgines, i només amb el que el compte pot veure. Només dades inventades."""

import csv
import io
from datetime import date
from urllib.parse import parse_qs, urlsplit

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core.models import AuditEntry
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.models import Member
from apps.members.tests.test_roster import (
    DOCUMENT,
    EXPORT,
    LIST,
    add_fee,
    admin_client,
    make_member,
    remove_permission,
)

pytestmark = pytest.mark.django_db
HTMX = {"HX-Request": "true"}


def joined(member, day):
    member.joined_on = day
    member.save(update_fields=["joined_on"])
    return member


@pytest.fixture
def club():
    return [
        joined(make_member(12, "Núria", "García", type_code="supporter"), date(2024, 5, 9)),
        joined(make_member(3, "Biel", "Rap", status="unpaid"), date(2024, 5, 10)),
        joined(
            make_member(
                7, "Àlex", "Mero", id_document_type="passport", id_document_number=DOCUMENT
            ),
            date(2024, 5, 11),
        ),
    ]


@pytest.fixture
def secretary(make_admin):  # noqa: F811
    return admin_client(make_admin("secretary"))


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return admin_client(make_admin("treasurer"))  # P4 amb «dades mínimes»: ni C2 ni data d'alta


def numbers(response):
    assert response.status_code == 200
    return [member.member_number for member, _fee in response.context["rows"]]


def search(client, text, **extra):
    return client.post(reverse(LIST), {"q": text, **extra})


# --- Criteri 1: sense accents ni majúscules ------------------------------------------------


# Paraula per paraula, en qualsevol ordre i amb comes o espais de més.
TEXTS = ["garcia", "GARCÍA", "nuria garcia", "NÚRIA", "garcia nuria", "garcía, núria", "nuria  gar"]


@pytest.mark.parametrize("text", TEXTS)
def test_1_the_search_ignores_accents_and_case(secretary, club, text):
    assert numbers(search(secretary, text)) == [12]


def test_1_like_characters_are_plain_text(secretary, club):
    assert numbers(search(secretary, "%")) == []
    assert numbers(search(secretary, "garcia biel")) == []  # cada paraula hi ha de ser
    assert numbers(search(secretary, "²")) == []  # `isdigit`, però no és cap número de soci


# --- Criteri 2: ni resultats, ni comptadors, ni missatges del que el compte no pot veure ----


def visible(response):
    """El que es llegeix, sense el que la persona ha escrit ni el testimoni CSRF."""
    html = response.content.decode().replace(str(response.context["csrf_token"]), "")
    return html.replace(response.context["listing"].text, "")


def test_2_without_c2_a_document_finds_nobody(make_admin, club):  # noqa: F811
    client = admin_client(make_admin("secretary"))
    assert numbers(search(client, DOCUMENT)) == [7]
    remove_permission("secretary", "members.field.identity")
    real, invented = search(client, DOCUMENT), search(client, "CAPDOCUMENT99")
    assert numbers(real) == numbers(invented) == []
    assert visible(real) == visible(invented)  # la resposta no diu que aquell document existeix
    assert "0 socis" in visible(real) and "document" not in visible(real)


def test_2_the_minimal_scope_has_no_joining_date_to_filter_or_sort(treasurer, club):
    plain = treasurer.get(reverse(LIST))
    assert numbers(plain) == [3, 7, 12]
    asked = {"des_de": "2024-05-10", "fins_a": "2024-05-10", "ordre": "-alta"}
    forced = treasurer.get(reverse(LIST), asked)
    assert numbers(forced) == [3, 7, 12]
    assert not forced.context["listing"].filtered
    for response in (plain, forced):
        html = response.content.decode()
        assert "Data d&#x27;alta" not in html and 'name="des_de"' not in html


def test_2_without_c1_the_birth_date_filters_do_not_exist(treasurer, club):
    forced = treasurer.get(reverse(LIST), {"sense_data": "on", "sense_comprovar": "on"})
    assert numbers(forced) == [3, 7, 12]
    assert not forced.context["listing"].filtered and "naixement" not in forced.content.decode()


def test_2_nobody_sorts_by_the_birth_date(secretary, club):
    for key in ("naixement", "person__birth_date", "-person__birth_date"):
        assert numbers(secretary.get(reverse(LIST), {"ordre": key})) == [3, 7, 12]


# --- Criteri 3: el text buscat no surt a cap adreça ----------------------------------------


def test_3_the_text_is_in_no_address(secretary, club):
    params = {"q": "garcia", "estat": "active", "ordre": "nom"}
    for headers in ({}, HTMX):
        response = secretary.post(reverse(LIST), params, headers=headers)
        assert numbers(response) == [12]
        html = response.content.decode()
        assert 'value="garcia"' in html and 'method="post"' in html
        for attribute in ("href", "action", "formaction", "hx-get", "hx-post", "hx-push-url"):
            for piece in html.split(f' {attribute}="')[1:]:
                assert "garcia" not in piece.split('"')[0].lower()
        assert "garcia" not in str(response.headers).lower()
    assert response["HX-Replace-Url"] == f"{reverse(LIST)}?estat=active&ordre=nom"


def test_3_a_text_in_the_address_does_not_search(secretary, club):
    response = secretary.get(reverse(LIST), {"q": "garcia"})
    assert numbers(response) == [3, 7, 12]
    assert "garcia" not in response.content.decode()


def test_3_the_browser_keeps_no_copy(secretary, club):
    html = secretary.get(reverse(LIST)).content.decode()
    assert 'hx-history="false"' in html and 'autocomplete="off"' in html
    assert "no-store" in secretary.get(reverse(LIST))["Cache-Control"]


def test_3_the_search_needs_the_csrf_token(make_admin, club):  # noqa: F811
    client = admin_client(make_admin("secretary"), csrf=True)
    assert search(client, "garcia").status_code == 403


def test_without_javascript_the_filters_go_to_the_address(secretary, club):
    """Sense text, el POST del formulari porta a l'adreça que es pot copiar."""
    data = {"q": "", "ordre": "-nom", "estat": "active", "tipus": "", "des_de": "2024-05-09"}
    response = secretary.post(reverse(LIST), data)
    assert response.status_code == 302
    target = urlsplit(response["Location"])
    assert parse_qs(target.query) == {
        "estat": ["active"], "des_de": ["2024-05-09"], "ordre": ["-nom"],
    }  # fmt: skip
    assert numbers(secretary.get(response["Location"])) == [7, 12]


# --- Criteri 4: dates, totes dues incloses -------------------------------------------------


def test_4_from_a_day_to_the_same_day(secretary, club):
    def found(**params):
        return numbers(secretary.get(reverse(LIST), params))

    assert found(des_de="2024-05-10", fins_a="2024-05-10") == [3]
    assert found(des_de="2024-05-10") == [3, 7]
    assert found(fins_a="2024-05-10") == [3, 12]


def test_4_dates_the_wrong_way_round_do_not_filter(secretary, club):
    response = secretary.get(reverse(LIST), {"des_de": "2024-05-11", "fins_a": "2024-05-09"})
    assert numbers(response) == [3, 7, 12]
    assert "La data final és anterior a la inicial." in response.content.decode()


def test_4_the_export_has_the_same_rows(secretary, club):
    data = {"format": "csv", "des_de": "2024-05-10", "fins_a": "2024-05-10"}
    body = secretary.post(reverse(EXPORT), data).content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(body), delimiter=";"))
    assert [row[0] for row in rows[1:]] == ["3"]


@pytest.mark.parametrize(
    ("wrong", "message"),
    [
        ({"des_de": "2024-05-11", "fins_a": "2024-05-09"}, "La data final és anterior"),
        ({"des_de": "ahir"}, "data vàlida"),
        ({"q": "g" * 101}, "100"),
    ],
)
def test_4_an_export_with_a_wrong_filter_goes_back_to_the_list(secretary, club, wrong, message):
    """Abans baixava tots els socis sense avisar."""
    response = secretary.post(reverse(EXPORT), {"format": "csv", **wrong})
    assert response.status_code == 200 and "Content-Disposition" not in response
    html = response.content.decode()
    assert "Llistat de socis" in html and message in html
    assert f'id="llistat-form" action="{reverse(LIST)}" hx-post="{reverse(LIST)}"' in html
    assert not AuditEntry.objects.filter(action="members.list.exported").exists()


# --- Criteri 5: ordre ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("order", "expected"),
    [
        ("", [3, 7, 12]),
        ("numero", [3, 7, 12]),
        ("-numero", [12, 7, 3]),
        ("nom", [12, 7, 3]),
        ("tipus", [7, 3, 12]),
        ("estat", [12, 7, 3]),
        ("-alta", [7, 3, 12]),
        ("inventada", [3, 7, 12]),
        ("--nom", [3, 7, 12]),
        ("person__last_name", [3, 7, 12]),
    ],
)
def test_5_known_columns_sort_and_any_other_is_the_default(secretary, club, order, expected):
    assert numbers(secretary.get(reverse(LIST), {"ordre": order})) == expected


def test_5_the_status_sorts_by_what_is_read(secretary):
    for number, status in enumerate(("unpaid", "pending", "left", "active"), start=1):
        make_member(number, status=status)
    assert numbers(secretary.get(reverse(LIST), {"ordre": "estat"})) == [4, 3, 1, 2]


def test_5_a_member_without_number_is_always_last(secretary, club):
    Member.objects.filter(member_number=7).update(member_number=None)
    assert numbers(secretary.get(reverse(LIST))) == [3, 12, None]
    assert numbers(secretary.get(reverse(LIST), {"ordre": "-numero"})) == [12, 3, None]


def test_5_the_header_says_which_column_sorts(secretary, club):
    html = secretary.get(reverse(LIST), {"ordre": "-nom"}).content.decode()
    assert html.count("aria-sort=") == 1
    header = html[html.index('aria-sort="descending"') :].split("</th>")[0]
    assert 'name="ordre" value="nom"' in header and "Soci" in header


# --- Criteri 6: pàgines --------------------------------------------------------------------


def test_6_the_next_page_keeps_filters_order_and_text(secretary, monkeypatch):
    monkeypatch.setattr("apps.core.listing.PER_PAGE", 2)
    for number in range(1, 6):
        make_member(number, "Pau", "García")
    make_member(6, "Pau", "García", status="left")
    make_member(7, "Pau", "Altre")
    data = {"q": "garcia", "estat": "active", "ordre": "-numero"}
    first = search(secretary, data.pop("q"), **data)
    assert numbers(first) == [5, 4]
    html = first.content.decode()
    # El botó «Següent» és del formulari, que ja porta el text, el filtre i l'ordre.
    assert '<input type="hidden" name="ordre" value="-numero">' in html
    assert 'form="llistat-form" name="pagina" value="2"' in html
    assert '<option value="active" selected>' in html
    second = secretary.post(reverse(LIST), {"q": "garcia", **data, "pagina": "2"}, headers=HTMX)
    assert numbers(second) == [3, 2]
    assert second["HX-Replace-Url"] == f"{reverse(LIST)}?estat=active&ordre=-numero"
    # Sense text, la pàgina sí que va a l'adreça que es copia.
    page = secretary.post(reverse(LIST), {**data, "pagina": "2"}, headers=HTMX)
    assert numbers(page) == [4, 3]
    assert page["HX-Replace-Url"] == f"{reverse(LIST)}?estat=active&ordre=-numero&pagina=2"
    assert numbers(secretary.get(page["HX-Replace-Url"])) == [4, 3]


# --- Criteri 7: consultes ------------------------------------------------------------------


def test_7_the_number_of_queries_does_not_grow_with_the_rows(secretary):
    def queries():
        with CaptureQueriesContext(connection) as captured:
            assert search(secretary, "garcia", ordre="nom").status_code == 200
        return len(captured)

    for number in (1, 2):
        add_fee(make_member(number, "Pau", "García"))
    queries()  # escalfa la memòria cau dels permisos
    few = queries()
    for number in range(3, 23):
        add_fee(make_member(number, "Pau", "García"))
    assert queries() == few
