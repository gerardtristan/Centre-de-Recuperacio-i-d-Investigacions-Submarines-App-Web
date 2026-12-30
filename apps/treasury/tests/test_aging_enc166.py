"""ENC-166 (b): «Pendents per antiguitat» (T1). La suma dels trams és el total pendent, cada càrrec
és en un sol tram i, sense P4, cap nom. Només dades inventades."""

import datetime

import pytest
from django.db import connection
from django.db.models import Sum
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.activities.models import Enrolment
from apps.activities.tests.helpers import an_outing
from apps.core import audit, business_settings, charges
from apps.core.models import Charge, Department, Role, RolePermission
from apps.core.money import euros
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.models import AnnualFee, Member
from apps.members.tests.test_admissions import a_type
from apps.treasury import aging
from apps.treasury.references import transfer_reference
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
S = Charge.Status
URL = reverse("administration:treasury_aging")
SYSTEM = audit.system("proves-enc166")
MANAGEMENT_ROLES = [code for code in R.values if code not in ("member", "visitor", "guest")]


def today():
    return timezone.localdate()


def ago(days):
    return today() - datetime.timedelta(days=days)


def a_charge(person, amount, created=0, *, status=S.PENDING, kind="licence", concept="Llicència"):
    charge = charges.create_charge(
        person, kind=kind, amount_cents=amount, concept=concept, origin="members", by=SYSTEM,
        department=Department.objects.get(name=Department.GENERAL),
    )  # fmt: skip
    moment = timezone.now() - datetime.timedelta(days=created)
    Charge.objects.filter(pk=charge.pk).update(created_at=moment, status=status)
    return Charge.objects.get(pk=charge.pk)


def a_fee(person, amount, due_on, **kwargs):
    member, _new = Member.objects.get_or_create(
        person=person,
        defaults={"type": a_type(), "status": "active", "joined_on": datetime.date(2020, 1, 15)},
    )
    charge = a_charge(person, amount, kind="fee", concept="Quota (prova)", **kwargs)
    AnnualFee.objects.create(
        member=member, period=due_on.year, kind="annual", charge=charge, due_on=due_on
    )
    return charge


def build_world(manager, nuria, pere):
    """Un càrrec a cada costat de cada límit (30 i 60 dies), de cada origen de la data, i dos que ja
    no es deuen."""
    due = timezone.now() - datetime.timedelta(days=31)
    enrolment = a_charge(pere, 400, 90, kind="enrolment", concept="Sortida inventada")
    Enrolment.objects.create(
        activity=an_outing(manager), person=pere, channel="account",
        status=Enrolment.Status.PENDING_PAYMENT, price_kind="member", price_cents=400,
        charge=enrolment, created_at=timezone.now(), payment_due_at=due,
    )  # fmt: skip
    a_charge(pere, 7777, 200, status=S.PAID)
    charges.cancel(a_charge(pere, 8888, 200), reason="Anul·lat (prova)", by=SYSTEM)
    return {
        "future": a_fee(nuria, 9000, ago(-1), created=300),  # creat fa molt, encara no ha vençut
        "today": a_charge(pere, 1, 0),
        "limit 30": a_charge(pere, 20, 30),
        "enrolment": enrolment,  # compta des del termini (31 dies), no des que es va crear (90)
        "limit 60": a_charge(pere, 3000, 60, status=S.RETURNED),
        "old": a_fee(pere, 50000, ago(61), status=S.RETURNED),
    }


@pytest.fixture
def world(make_admin, make_person):  # noqa: F811
    people = make_person("Núria", "Coll"), make_person("Pere", "Roca")
    return build_world(make_admin(R.COURSES_MANAGER), *people)


def test_criterion_4_the_buckets_add_up_to_the_open_total(world):
    rows, buckets = aging.aging(today())
    assert [(b.number, b.label, b.count, b.cents) for b in buckets] == [
        (0, "Encara no ha vençut", 1, 9000),
        (1, "De 0 a 30 dies", 2, 21),
        (2, "De 31 a 60 dies", 2, 3400),
        (3, "Més de 60 dies", 1, 50000),
    ]
    open_total = Charge.objects.filter(status__in=(S.PENDING, S.RETURNED)).aggregate(
        n=Sum("amount_cents")
    )["n"]
    assert sum(b.cents for b in buckets) == open_total == 62421
    assert {row.pk: row.bucket for row in rows} == {
        world[name].pk: number
        for name, number in {
            "future": 0, "today": 1, "limit 30": 1, "enrolment": 2, "limit 60": 2, "old": 3,
        }.items()
    }  # fmt: skip


def test_the_limits_are_the_setting(world, make_admin):  # noqa: F811
    business_settings.change(aging.BUCKETS, [1, 45], make_admin(R.TREASURER))
    _rows, buckets = aging.aging(today())
    assert [(b.label, b.count) for b in buckets] == [
        ("Encara no ha vençut", 1), ("De 0 a 1 dies", 1), ("De 2 a 45 dies", 2),
        ("Més de 45 dies", 2),
    ]  # fmt: skip


def test_without_charges_every_bucket_is_zero(make_admin):  # noqa: F811
    response = client_for(make_admin(R.TREASURER)).get(URL)
    assert [item["bucket"].cents for item in response.context["buckets"]] == [0] * 4
    assert "No hi ha cap càrrec per cobrar." in main_of(response.content.decode())


# --- La pantalla ----------------------------------------------------------------------------------


def shown(response, world):
    assert response.status_code == 200
    names = {charge.pk: name for name, charge in world.items()}
    return [names[row["charge"].pk] for row in response.context["rows"]]


def test_the_oldest_first_and_the_filters(world, make_admin):  # noqa: F811
    client = client_for(make_admin(R.TREASURER))
    everything = ["old", "limit 60", "enrolment", "limit 30", "today", "future"]
    response = client.get(URL)
    assert shown(response, world) == everything
    assert [row["days"] for row in response.context["rows"]] == [61, 60, 31, 30, 0, 0]
    assert response.context["total"] == euros(62421)
    for filters, expected in (
        ({"tram": "2"}, ["limit 60", "enrolment"]),
        ({"estat": "returned"}, ["old", "limit 60"]),
        ({"tram": "0"}, ["future"]),
        ({"tram": "9"}, everything),  # un valor escrit a mà no filtra
        ({"ordre": "-import"}, ["old", "future", "limit 60", "enrolment", "limit 30", "today"]),
    ):
        response = client.get(URL, filters)
        assert shown(response, world) == expected
        assert response.context["total"] == euros(62421)  # els comptadors, sempre del total
    for text, expected in {
        "nuria": ["future"],
        "sortida": ["enrolment"],
        "500,00": ["old"],
        transfer_reference(world["today"]): ["today"],
    }.items():
        assert shown(client.post(URL, {"q": text}), world) == expected, text


def test_criterion_5_without_p4_there_is_no_name(world, make_admin):  # noqa: F811
    account = make_admin(R.TREASURER)
    with_names = main_of(client_for(account).get(URL).content.decode())
    assert "Núria Coll" in with_names and "Pere Roca" in with_names
    RolePermission.objects.filter(role__code=R.TREASURER, permission_code="members.list").delete()
    client = client_for(account)
    html = main_of(client.get(URL).content.decode())
    assert "Núria" not in html and "Roca" not in html and "ordre-persona" not in html
    assert shown(client.post(URL, {"q": "nuria"}), world) == []
    assert shown(client.get(URL, {"ordre": "persona"}), world)[0] == "old"  # l'ordre per defecte


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_t1_only(make_admin, role):  # noqa: F811
    expected = 200 if role in (R.TREASURER, R.ADMINISTRATOR) else 404
    assert client_for(make_admin(role)).get(URL).status_code == expected


def test_the_queries_do_not_grow_with_the_rows(world, make_admin, make_person):  # noqa: F811
    client = client_for(make_admin(R.TREASURER))
    client.get(URL)

    def queries():
        with CaptureQueriesContext(connection) as captured:
            client.get(URL)
        return len(captured)

    before = queries()
    for name in ("Anna", "Marta", "Joan"):
        a_fee(make_person(name, "Font"), 100, ago(5))
    assert queries() == before
