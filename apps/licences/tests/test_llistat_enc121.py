"""ENC-121 (b) (decisió 134): el llistat de llicències amb el servei comú: cerca, dates, ordre i
els filtres d'abans; sense C6, ni el número ni la caducitat. Només dades inventades."""

import datetime

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Person, Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.licences.models import Licence

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:licences")
EXT = {"origin": "external", "price_kind": None, "price_cents": None, "status": "active"}


def day(delta):
    return timezone.localdate() + datetime.timedelta(days=delta)


@pytest.fixture
def licences(make_licence, make_person):
    def add(first, last, expires, **fields):
        return make_licence(
            person=make_person(first, last), starts_on=day(expires - 300), expires_on=day(expires),
            **{**EXT, **fields},
        )  # fmt: skip

    add("Núria", "García", 200, federation_number="F-41")
    add("Joan", "Bosch", -90, federation_number="F-7")
    add("Àlex", "Zamora", 20, federation_number="F-30")
    # Sense confirmar, la data no es veu: ni filtra ni ordena.
    add("Eva", "Mas", 5, expiry_confirmed=False, origin="imported_m01")


@pytest.fixture
def client(make_admin):  # noqa: F811
    return admin_client(make_admin(R.SECRETARY))


def names(response):
    assert response.status_code == 200
    return [row.person.first_name for row in response.context["rows"]]


def test_by_default_the_next_to_expire_first_and_the_expired_at_the_end(client, licences):
    assert names(client.get(LIST)) == ["Àlex", "Núria", "Eva", "Joan"]
    assert names(client.get(LIST, {"ordre": "titular"})) == ["Joan", "Núria", "Eva", "Àlex"]
    assert names(client.get(LIST, {"ordre": "federation_number"})) == names(client.get(LIST))
    Licence.objects.filter(person__first_name="Àlex").update(
        status="cancelled", cancellation_reason="Motiu inventat."
    )
    assert names(client.get(LIST)) == ["Núria", "Eva", "Joan", "Àlex"]


def test_the_closed_ones_are_at_the_end_in_both_directions(
    client, licences, make_licence, make_person
):
    make_licence(person=make_person("Pau", "Roca"), starts_on=day(0), expires_on=day(300), **EXT)
    assert names(client.get(LIST)) == ["Àlex", "Núria", "Pau", "Eva", "Joan"]
    assert names(client.get(LIST, {"ordre": "-caduca"})) == ["Pau", "Núria", "Àlex", "Eva", "Joan"]


def test_search_by_holder_or_number(client, licences):
    assert names(client.post(LIST, {"q": "garcia"})) == ["Núria"]
    assert names(client.post(LIST, {"q": "f-30"})) == ["Àlex"]
    assert len(names(client.get(LIST, {"q": "garcia"}))) == 4  # a l'adreça no fa res
    found = client.post(LIST, {"q": "a", "estat": "expired"}, headers={"HX-Request": "true"})
    assert found["HX-Replace-Url"] == f"{LIST}?estat=expired"
    Person.objects.filter(first_name="Núria").update(status="anonymised", anonymous_ref="A-9999")
    assert names(client.post(LIST, {"q": "garcia"})) == []
    assert names(client.post(LIST, {"q": "f-41"})) == []


def test_expiry_dates_and_the_filters_it_had(client, licences):
    def listed(**data):
        return names(client.get(LIST, data))

    assert listed(des_de=str(day(20)), fins_a=str(day(20))) == ["Àlex"]
    assert listed(des_de=str(day(0))) == ["Àlex", "Núria"]  # l'Eva no té cap data confirmada
    assert listed(estat="expired") == ["Joan"] and listed(estat="unconfirmed") == ["Eva"]
    assert listed(estat="to_renew") == listed(venciment="30") == ["Àlex"]


def test_without_c6_neither_the_number_nor_the_expiry_can_be_guessed(client, licences):
    RolePermission.objects.filter(
        role__code=R.SECRETARY, permission_code="licences.field.details"
    ).delete()
    by_name = ["Joan", "Núria", "Eva", "Àlex"]
    page = client.get(LIST).content.decode()
    assert "F-41" not in page and 'name="des_de"' not in page and "ordre-caduca" not in page
    assert names(client.get(LIST)) == by_name
    assert names(client.post(LIST, {"q": "f-41"})) == []
    for data in ({"ordre": "caduca"}, {"des_de": str(day(100))}, {"venciment": "30"}):
        assert names(client.get(LIST, data)) == by_name, data


def test_the_status_filter_and_the_pages_do_not_query_by_row(
    client, licences, make_licence, make_person, monkeypatch
):
    def queries():
        with CaptureQueriesContext(connection) as captured:
            client.get(LIST, {"estat": "valid"})
        return len(captured)

    queries()
    few = queries()
    for number in range(5):
        make_licence(
            person=make_person("Pau", f"Prova {number}"), starts_on=day(-10),
            expires_on=day(150 + number), **EXT,
        )  # fmt: skip
    assert queries() == few
    monkeypatch.setattr("apps.core.listing.PER_PAGE", 4)
    second = client.get(LIST, {"estat": "valid", "pagina": "2"})
    assert len(names(second)) == 2 and "Pàgina 2 de 2" in second.content.decode()
