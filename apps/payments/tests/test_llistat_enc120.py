"""ENC-120 (decisió 134): el servei comú de llistats, als pagaments. Es busca per concepte, import i
referència i, només amb P4, pel pagador. Només dades inventades."""

from datetime import UTC, datetime

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core.models import Person, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments.tests.test_payments_list import URL, R, S, fee, in_progress
from apps.treasury.references import transfer_reference
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db


def created(attempt, when, **fields):
    """La data la posa la base de dades: aquí es canvia directament."""
    columns = {"created_at": when, **fields}
    sets = ", ".join(f"{name} = %s" for name in columns)
    with connection.cursor() as cursor:
        cursor.execute(
            f"UPDATE payments_paymentattempt SET {sets} WHERE id = %s",  # noqa: S608
            [*columns.values(), attempt.pk],
        )
    return attempt


@pytest.fixture
def payments(make_person):
    nuria, biel = make_person("Núria", "Coll"), make_person("Biel", "Rap")
    return {
        "quota": created(
            in_progress(fee(nuria, "Quota 2027", 9000)),
            datetime(2026, 5, 9, 21, 59, tzinfo=UTC),  # 23.59 del dia 9 a Barcelona
            provider_order_id="ORD-PROVA-77",
        ),
        "curs": created(
            in_progress(fee(biel, "Curs d'iniciació", 123450)),
            datetime(2026, 5, 9, 22, 1, tzinfo=UTC),  # 00.01 del dia 10
        ),
        "nit": created(
            in_progress(fee(biel, "Immersió nocturna", 3500)),
            datetime(2026, 5, 11, 10, tzinfo=UTC),
        ),
    }


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return client_for(make_admin(R.TREASURER))


def found(response, payments):
    assert response.status_code == 200
    names = {attempt.pk: name for name, attempt in payments.items()}
    return [names[row["attempt"].pk] for row in response.context["rows"]]


def without(role, code):
    RolePermission.objects.filter(role__code=role, permission_code=code).delete()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("iniciacio", ["curs"]),  # criteri 1: sense accents
        ("NURIA coll", ["quota"]),
        ("coll, nuria", ["quota"]),
        ("coll quota", ["quota"]),  # cada paraula, en un camp o en un altre
        ("coll iniciacio", []),
        ("90", ["quota"]),
        ("1.234,50 €", ["curs"]),
        ("ord-prova-77", ["quota"]),
        ("res de res", []),
    ],
)
def test_1_search_by_concept_amount_order_and_payer(treasurer, payments, text, expected):
    assert found(treasurer.post(URL, {"q": text}), payments) == expected


def test_1_search_by_the_transfer_reference(treasurer, payments):
    reference = transfer_reference(payments["nit"].charge)
    joined = reference.replace("-", "")
    for text in (reference.lower(), joined, f"{joined[:-6]} {joined[-6:-1]} {joined[-1]}"):
        assert found(treasurer.post(URL, {"q": text}), payments) == ["nit"], text


def test_enc_132_an_empty_reference_prefix_does_not_break_the_search(treasurer, payments, settings):
    settings.TRANSFER_REFERENCE_PREFIX = ""
    assert found(treasurer.post(URL, {"q": "Coll"}), payments) == ["quota"]


def visible(response):
    html = response.content.decode().replace(str(response.context["csrf_token"]), "")
    return html.replace(response.context["listing"].text, "")


def test_2_without_p4_a_name_finds_no_payment(treasurer, payments):
    assert found(treasurer.post(URL, {"q": "Coll"}), payments) == ["quota"]
    without(R.TREASURER, "members.list")
    real, invented = treasurer.post(URL, {"q": "Coll"}), treasurer.post(URL, {"q": "Zzzz"})
    assert found(real, payments) == found(invented, payments) == []
    assert visible(real) == visible(invented)  # la resposta no diu que aquell pagador existeix
    assert "0 intents" in visible(real) and "pagador" not in visible(real).lower()
    assert found(treasurer.post(URL, {"q": "Coll Quota"}), payments) == []
    assert found(treasurer.post(URL, {"q": "Quota"}), payments) == ["quota"]


def test_2_without_t1_a_transfer_reference_finds_no_payment(treasurer, payments):
    reference = transfer_reference(payments["nit"].charge)
    without(R.TREASURER, "treasury.view")
    for text in (reference, reference.replace("-", "")):
        assert found(treasurer.post(URL, {"q": text}), payments) == []


def test_2_an_anonymised_payer_is_not_found_by_name(treasurer, payments):
    person = payments["quota"].charge.person
    Person.objects.filter(pk=person.pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0042"
    )
    assert found(treasurer.post(URL, {"q": "Coll"}), payments) == []
    assert found(treasurer.post(URL, {"q": "Coll Quota"}), payments) == []


def test_3_the_browser_keeps_no_copy(treasurer, payments):
    response = treasurer.post(URL, {"q": "coll"})
    html = response.content.decode()
    assert 'hx-history="false"' in html and 'autocomplete="off"' in html
    assert "no-store" in response["Cache-Control"]


def test_3_the_text_is_in_no_address(treasurer, payments):
    data = {"q": "coll", "estat": S.IN_PROGRESS}
    response = treasurer.post(URL, data, headers={"HX-Request": "true"})
    assert response["HX-Replace-Url"] == f"{URL}?estat=in_progress"
    assert "coll" not in str(response.headers).lower()
    assert found(treasurer.get(URL, {"q": "coll"}), payments) == ["nit", "curs", "quota"]


def test_4_from_a_day_to_the_same_day_in_local_time(treasurer, payments):
    def days(**params):
        return found(treasurer.get(URL, params), payments)

    assert days(des_de="2026-05-10", fins_a="2026-05-10") == ["curs"]
    assert days(fins_a="2026-05-09") == ["quota"]
    assert days(des_de="2026-05-10") == ["nit", "curs"]


@pytest.mark.parametrize(
    ("order", "expected"),
    [
        ("", ["nit", "curs", "quota"]),
        ("data", ["quota", "curs", "nit"]),
        ("import", ["nit", "quota", "curs"]),
        ("-concepte", ["quota", "nit", "curs"]),
        ("charge__person__last_name", ["nit", "curs", "quota"]),
    ],
)
def test_5_order(treasurer, payments, order, expected):
    assert found(treasurer.get(URL, {"ordre": order}), payments) == expected


def test_6_the_next_page_keeps_filters_order_and_text(treasurer, payments, monkeypatch):
    monkeypatch.setattr("apps.core.listing.PER_PAGE", 1)
    data = {"q": "rap", "estat": S.IN_PROGRESS, "ordre": "import", "pagina": "2"}
    assert found(treasurer.post(URL, data), payments) == ["curs"]


def test_7_the_number_of_queries_does_not_grow_with_the_rows(treasurer, make_person):
    def queries():
        with CaptureQueriesContext(connection) as captured:
            assert treasurer.post(URL, {"q": "coll"}).status_code == 200
        return len(captured)

    person = make_person("Núria", "Coll")
    for _n in range(2):
        in_progress(fee(person))
    queries()
    few = queries()
    for _n in range(15):
        in_progress(fee(person))
    assert queries() == few


def test_the_filter_from_the_work_queue_still_works(treasurer, payments):
    """Els enllaços que ja hi havia, amb l'estat a l'adreça, filtren igual."""
    assert reverse("administration:payments_list") == URL
    assert found(treasurer.get(URL, {"estat": S.PAID}), payments) == []
