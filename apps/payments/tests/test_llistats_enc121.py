"""ENC-121 (a) (decisió 134, lot A): els llistats de pagaments amb el servei comú. Proven: (1)
cerca, dates i ordre; (2) els filtres que ja hi havia; (3) l'IBAN no és mai un camp de cerca.
Només dades inventades."""

from datetime import UTC, date, datetime

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core.models import Person, Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.tests.test_cards import make_member
from apps.payments.models import DirectDebitRemittance, SepaMandate
from apps.payments.tests import test_mandates
from apps.payments.tests.test_mandates_list import account, member, members, sign, text  # noqa: F401
from apps.payments.tests.test_remittances import collection_date, new_member, signer  # noqa: F401
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
MANDATES = reverse("administration:payments_mandates")
REMITTANCES = reverse("administration:payments_remittances")


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return client_for(make_admin(R.TREASURER))


def without(role, code):
    RolePermission.objects.filter(role__code=role, permission_code=code).delete()


# --- Mètodes i mandats ---------------------------------------------------------------------------


def names(response):
    assert response.status_code == 200
    return [row["member"].person.first_name for row in response.context["rows"]]


def test_1_mandates_by_person_number_and_reference(treasurer, members):  # noqa: F811
    for wanted, expected in {
        "oriol": ["Oriol"],
        "0239": ["Oriol"],
        "CRIS001287m01": ["Anna"],
        "²": [],
        "9" * 60: [],
    }.items():
        assert names(treasurer.post(MANDATES, {"q": wanted})) == expected, wanted


def test_3_no_piece_of_the_iban_finds_a_mandate(treasurer, members):  # noqa: F811
    last4 = SepaMandate.objects.get().bank_account.iban_last4
    for wanted in (test_mandates.IBAN, last4, f"ES … {last4}", "4242"):
        response = treasurer.post(MANDATES, {"q": wanted})
        assert names(response) == [], wanted


def test_1_names_only_with_p4_and_never_an_anonymised_one(make_admin, treasurer, members):  # noqa: F811
    Person.objects.filter(first_name="Oriol").update(status="anonymised", anonymous_ref=1)
    assert names(treasurer.post(MANDATES, {"q": "oriol"})) == []
    without(R.TREASURER, "members.list")
    response = treasurer.post(MANDATES, {"q": "laia"})
    assert names(response) == [] and "Número de soci o mandat" in response.content.decode()
    assert names(treasurer.post(MANDATES, {"q": "502"})) == ["Laia"]


def test_1_mandates_by_signature_date_and_order(treasurer, members, sign):  # noqa: F811
    """La data és la del mandat que es veu, el darrer; en hora de Barcelona."""
    SepaMandate.objects.update(signed_at=datetime(2026, 11, 9, 23, 30, tzinfo=UTC))  # el dia 10
    assert names(treasurer.get(MANDATES)) == ["Anna", "Laia", "Oriol", "Jordi"]
    by_name = names(treasurer.get(MANDATES, {"ordre": "soci"}))
    assert by_name == ["Anna", "Jordi", "Laia", "Oriol"]
    day = {"des_de": "2026-11-10", "fins_a": "2026-11-10"}
    assert names(treasurer.get(MANDATES, day)) == ["Anna"]
    sign(test_mandates.OTHER_IBAN)  # substitueix el primer: ja no el busca ningú
    assert names(treasurer.get(MANDATES, day)) == []
    assert names(treasurer.post(MANDATES, {"q": "CRIS001287M01"})) == []


def test_2_the_consultation_scope_cannot_ask_about_mandates(make_admin, members):  # noqa: F811
    """Amb «Cons.» només es veu si té mètode: ni la cerca, ni les dates, ni l'ordre, ni el filtre
    no diuen res més."""
    client = client_for(make_admin(R.SECRETARY))
    everybody = names(client.get(MANDATES))
    assert len(everybody) == 4
    assert names(client.post(MANDATES, {"q": "CRIS001287M01"})) == []
    assert names(client.post(MANDATES, {"q": "oriol"})) == ["Oriol"]
    for asked in ({"metode": "saved_card"}, {"des_de": "2030-01-01"}, {"ordre": "-signatura"}):
        assert names(client.get(MANDATES, asked)) == everybody, asked


def test_the_mandates_come_in_pages_with_the_same_queries(treasurer, members):  # noqa: F811
    with CaptureQueriesContext(connection) as few:
        treasurer.get(MANDATES)
    for number in range(600, 655):
        make_member("Pere", number=number, document=f"0000{number}X")
    with CaptureQueriesContext(connection) as many:
        response = treasurer.get(MANDATES)
    assert len(many) == len(few) and len(response.context["rows"]) == 50
    assert "59 de 59 socis actius" in response.content.decode()


# --- Remeses -------------------------------------------------------------------------------------


@pytest.fixture
def remittances(make_admin):  # noqa: F811
    by = make_admin(R.ADMINISTRATOR)
    for period, day, cents in (
        ("2026-11", date(2026, 11, 20), 123450),
        ("2026-12 Júnior", date(2026, 12, 20), 9000),
    ):
        DirectDebitRemittance.objects.create(
            period=period, collection_date=day, total_cents=cents, item_count=1, created_by=by
        )


def periods(response):
    assert response.status_code == 200
    return [remittance.period for remittance in response.context["listing"].page]


def test_1_remittances_by_period_amount_date_and_order(treasurer, remittances):
    first, second = "2026-11", "2026-12 Júnior"
    bar = {"ordre": "-cobrament"}  # el camp ocult de la barra
    assert periods(treasurer.get(REMITTANCES)) == [second, first]
    assert periods(treasurer.post(REMITTANCES, {**bar, "q": "junior"})) == [second]
    assert periods(treasurer.post(REMITTANCES, {**bar, "q": "1.234,50"})) == [first]
    day = {"des_de": "2026-11-20", "fins_a": "2026-11-20"}
    assert periods(treasurer.get(REMITTANCES, day)) == [first]
    assert periods(treasurer.get(REMITTANCES, {"ordre": "import"})) == [second, first]
    assert periods(treasurer.get(REMITTANCES, {"ordre": "periode"})) == [first, second]


def test_the_search_never_creates_a_remittance(treasurer, remittances, signer, text):  # noqa: F811
    """El POST de la barra només llegeix, també amb els camps de «Sí, crea la remesa»."""
    new_member(3, signer=signer, text=text)  # hi ha una quota per cobrar
    day = str(collection_date())
    form = {"period": "x", "collection_date": day, "previewed": day, "confirm": "1"}
    response = treasurer.post(REMITTANCES, {**form, "ordre": "", "q": "cap"})
    assert "Cap remesa amb aquests filtres." in response.content.decode()
    assert response.context["preview"] is None and DirectDebitRemittance.objects.count() == 2
