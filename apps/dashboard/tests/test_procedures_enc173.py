"""ENC-173 (Lapso; decisió 134): «Quant triga cada tràmit» al dashboard. Els casos i el
càlcul són a `core/tests/test_durations_enc173.py`. Cada enllaç
demana el permís del seu mòdul. Dades inventades."""

import pytest
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core import business_settings
from apps.core.models import Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_durations_enc173 import a_charge, a_join, ago, period
from apps.dashboard import procedures
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
URL = reverse("administration:dashboard")
CODE = "procedure_times"


@pytest.fixture(autouse=True)
def no_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def charges(make_person):
    """Cinc cobraments acabats, de 0, 1, 2, 9 i 40 dies, i un d'obert."""
    person = make_person("Núria", "Coll")
    for days in (0, 1, 2, 9, 40):
        a_charge(person, ago(days, 9), ago(0, 10))
    a_charge(person, ago(3))


def row_of(response, code="payment"):
    block = next(b for b in response.context["blocks"] if b["code"] == CODE)
    return next(row for row in block["procedures"] if row["code"] == code)


def test_the_block_says_how_long_and_where(charges, make_admin):  # noqa: F811
    response = client_for(make_admin(R.TREASURER)).get(URL, {"periode": "last_12_months"})
    row = row_of(response)
    assert (row["cases"], row["median"], row["slow"]) == (5, "2 dies", "40 dies")
    assert (row["open"], row["slowest"]) == (1, None)
    files = [(str(label), n) for label, n, _percent in row["stages"][0]["files"]]
    assert files == [
        ("El mateix dia", "1"), ("D'1 a 3 dies", "2"), ("De 4 a 7 dies", "0"),
        ("De 8 a 14 dies", "1"), ("De 15 a 30 dies", "0"), ("Més de 30 dies", "1"),
    ]  # fmt: skip
    html = main_of(response.content.decode())
    block = html[html.index(f'id="bloc-{CODE}"') :]
    block = block[: block.index("</section>")]
    assert "Núria" not in block and "Coll" not in block and "style=" not in block
    # Criteri 4: el gràfic porta la taula equivalent.
    assert "Veure-ho en una taula" in block and "<caption" in block
    assert row_of(response, "licence")["median"] is None and "Encara n'hi ha pocs" in block


def test_the_setting_says_how_many_cases_are_enough(charges, make_admin):  # noqa: F811
    business_settings.change(procedures.MIN_CASES, 6, make_admin(R.ADMINISTRATOR))
    row = row_of(client_for(make_admin(R.TREASURER)).get(URL, {"periode": "last_12_months"}))
    assert (row["cases"], row["median"], row["slow"], row["stages"]) == (5, None, None, [])


def test_each_link_needs_the_permission_of_its_module(charges, make_admin):  # noqa: F811
    client = client_for(make_admin(R.TREASURER))
    aging = reverse("administration:treasury_aging")
    assert [url for url, _label in row_of(client.get(URL))["links"]] == [aging]
    assert client.get(aging).context["count"] == row_of(client.get(URL))["open"]
    RolePermission.objects.filter(role__code=R.TREASURER, permission_code="treasury.view").delete()
    assert row_of(client_for(make_admin(R.TREASURER)).get(URL))["links"] == []


def test_every_link_is_a_catalog_permission_and_a_screen(make_admin):  # noqa: F811
    client = client_for(make_admin(R.ADMINISTRATOR))
    for row in procedures.rows(
        procedures.results(*period()), make_admin(R.ADMINISTRATOR), None, lambda counts: counts
    ):
        assert row["links"], row["code"]
        for url, _label in row["links"]:
            assert client.get(url).status_code == 200, url


def test_the_queries_do_not_grow_with_the_cases(charges, make_person):
    def queries():
        with CaptureQueriesContext(connection) as captured:
            procedures.results(*period())
        return len(captured)

    a_join(make_person("Anna"), ago(30), ago(20), ago(5))
    before = queries()
    for name in ("Marta", "Joan", "Ona"):
        a_join(make_person(name), ago(30), ago(20), ago(5))
    assert queries() == before
