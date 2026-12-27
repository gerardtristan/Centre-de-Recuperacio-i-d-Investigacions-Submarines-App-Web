"""ENC-027 (MAN-38; P-1112): «Registra un pagament a mà» a la fila d'un participant i a la d'una
llicència amb el càrrec pendent. Només amb M14; la ruta i el servei ho tornen a comprovar. Dades
inventades."""

# ruff: noqa: F811

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.activities.models import Enrolment
from apps.activities.tests.helpers import an_outing
from apps.core import audit, charges, events
from apps.core.models import Charge, Department, Event, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences.listing import licence_list
from apps.licences.models import Licence, LicenceType
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
SYSTEM = audit.system("proves-enc027")
LABEL = "Registra un pagament a mà"


def charge_of(person, origin, kind):
    return charges.create_charge(
        person, kind=kind, amount_cents=4500, concept="Càrrec inventat", origin=origin, by=SYSTEM,
        department=Department.objects.get(name=Department.GENERAL),
    )  # fmt: skip


@pytest.fixture
def enrolment(make_admin, make_person):
    person = make_person("Núria", "Coll")
    return Enrolment.objects.create(
        activity=an_outing(make_admin(R.COURSES_MANAGER)), person=person,
        status=Enrolment.Status.PENDING_PAYMENT, channel="account", price_kind="member",
        price_cents=4500, charge=charge_of(person, "activities", Charge.Kind.ENROLMENT),
        created_at=timezone.now(),
    )  # fmt: skip


@pytest.fixture
def licence(make_person):
    person = make_person("Pere", "Roca")
    annual = LicenceType.objects.create(
        name="Anual (inventada)", category="amateur", validity_rule="calendar_year"
    )
    return Licence.objects.create(
        person=person, licence_type=annual, status=Licence.Status.REQUESTED, origin="club",
        validity_rule=annual.validity_rule, price_kind="member", price_cents=4500,
        starts_on="2027-01-01", expires_on="2027-12-31",
        charge=charge_of(person, "licences", Charge.Kind.LICENCE),
    )  # fmt: skip


@pytest.fixture(params=["enrolment", "licence"])
def case(request):
    """(fila amb el càrrec, pantalla on ha de sortir l'enllaç, estat quan ja és pagada)."""
    row = request.getfixturevalue(request.param)
    if request.param == "licence":
        return row, reverse("administration:licences"), Licence.Status.PAID
    url = reverse("administration:activity_participants", args=[row.activity_id])
    return row, url, Enrolment.Status.CONFIRMED


def link_of(row):
    return reverse("administration:treasury_manual_payment", args=[row.charge_id])


def shows(account, url, text):
    response = client_for(account).get(url)
    assert response.status_code == 200
    return text in main_of(response.content.decode())


def test_the_treasurer_gets_the_link_and_the_payment_settles_the_row(case, make_admin):
    row, url, settled = case
    treasurer = make_admin(R.TREASURER)
    assert shows(treasurer, url, f'href="{link_of(row)}"') is True
    assert client_for(treasurer).get(link_of(row)).status_code == 200
    charges.record_manual_payment(row.charge, reason="Efectiu (prova)", by=treasurer)
    events.deliver(Event.objects.get(name=events.CHARGE_PAID).pk)
    row.refresh_from_db()
    assert row.status == settled
    assert shows(treasurer, url, LABEL) is False


def test_without_m14_the_list_has_no_link_and_the_route_is_not_found(case, make_admin):
    row, url, _settled = case
    # Veu les dues llistes, però no té M14 (tret a l'editor).
    administrator = make_admin(R.ADMINISTRATOR, without=["core.charges.record_manual"])
    assert shows(administrator, url, LABEL) is False
    assert client_for(administrator).get(link_of(row)).status_code == 404


def test_nobody_gets_the_link_for_their_own_charge(case, make_admin):
    row, url, _settled = case
    treasurer = make_admin(R.TREASURER)
    Charge.objects.filter(pk=row.charge_id).update(person=treasurer.person)
    assert shows(treasurer, url, LABEL) is False


def copy_row(row, person):
    """La mateixa fila per a una altra persona, amb el seu propi càrrec pendent."""
    values = {
        f.attname: getattr(row, f.attname) for f in row._meta.concrete_fields if f.name != "id"
    }
    charge = charge_of(person, row.charge.origin, row.charge.kind)
    type(row).objects.create(**values | {"person_id": person.pk, "charge_id": charge.pk})


def test_the_charge_of_each_row_is_read_with_the_list(case, make_admin, make_person):
    row, url, _settled = case
    client = client_for(make_admin(R.TREASURER))
    client.get(url)  # la primera petició també omple memòries cau

    def queries():
        with CaptureQueriesContext(connection) as captured:
            client.get(url)
        return sum('"core_charge"' in query["sql"] for query in captured)

    one = queries()
    for name in ("Anna", "Marta"):
        copy_row(row, make_person(name, "Font"))
    assert queries() == one
    assert client.get(url).content.decode().count(LABEL) == 3


def test_the_expiry_filter_reads_the_charges_with_the_list(licence, make_admin, make_person):
    """Amb el filtre de venciment les files venen d'`expiring`, no de la llista sencera: les
    consultes de la llista no creixen amb les llicències."""
    today = timezone.localdate()
    Licence.objects.update(
        status=Licence.Status.ACTIVE, expiry_confirmed=True, starts_on=today, expires_on=today
    )
    licence.refresh_from_db()
    treasurer = make_admin(R.TREASURER)

    def queries():
        with CaptureQueriesContext(connection) as captured:
            rows = licence_list(treasurer, expiring_within=60)
        assert all(row.payable_charge_id for row in rows)
        return len(captured), len(rows)

    one, rows = queries()
    assert rows == 1
    for name in ("Anna", "Marta", "Rosa"):
        copy_row(licence, make_person(name, "Font"))
    assert queries() == (one, 4)
