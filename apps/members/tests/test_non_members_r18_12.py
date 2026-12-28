"""El llistat de no socis (RN-M01-109; R18-12 i ENC-138, decisions 126 i 134): qui hi entra (P24),
què s'hi veu (nom, correu, data d'alta i el que té per pagar; cap document, data de naixement,
telèfon ni adreça), la cerca, els filtres i l'ordre, i la migració dels permisos. Només
dades inventades."""

# ruff: noqa: F811

import datetime
import importlib

import pytest
from django.apps import apps as django_apps
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_PERSONAL
from apps.core import audit, charges, guest_links
from apps.core.models import Charge, PermissionMatrixVersion, Person, Role, RolePermission
from apps.core.permission_catalog import CATALOG
from apps.core.permissions import scope_for
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.models import Member
from apps.members.permissions import P24, ROUTES
from apps.members.tests.test_roster import make_member
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
URL = reverse("administration:non_members")
SYSTEM = audit.system("proves-r18-12")
WITH_P24 = {R.SECRETARY, R.TREASURER, R.ADMINISTRATOR}
CONTACT = "members.users.contact"  # P25
migration = importlib.import_module("apps.core.migrations.0137_non_members_file_permissions")
MANAGEMENT_ROLES = [code for code in R.values if code not in ("member", "visitor", "guest")]


def person(first, last, *, origin="guest", **fields):
    return Person.objects.create(first_name=first, last_name=last, origin=origin, **fields)


def owe(who, cents, status=Charge.Status.PENDING):
    charge = charges.create_charge(
        who, kind="fee", amount_cents=cents, concept="Inscripció al curs (prova)",
        origin="activities", by=SYSTEM,
    )  # fmt: skip
    Charge.objects.filter(pk=charge.pk).update(status=status)
    return charge


def names(response):
    assert response.status_code == 200
    return [str(p) for p in response.context["listing"].page]


def page(account):
    response = client_for(account).get(URL)
    assert response.status_code == 200
    return main_of(response.content.decode())


def has(html, text):
    """`in` amb un booleà: una fallada no fa que pytest comparï pàgines senceres."""
    return text in html


def test_p24_and_p25_start_with_the_roles_of_the_plan(make_admin):
    p24, p25 = CATALOG[P24], CATALOG[CONTACT]
    assert (p24.ref, str(p24.description)) == ("P24", "No socis: llistat i fitxa")
    assert (p25.ref, str(p25.description)) == ("P25", "Telèfon i adreça dels no socis")
    for permission in (p24, p25):
        assert not permission.protected and permission.touches_personal_data
    for role in MANAGEMENT_ROLES:
        account = make_admin(role)
        assert scope_for(account, P24) == ("all" if role in WITH_P24 else None)
        assert scope_for(account, CONTACT) == {
            R.SECRETARY: "all", R.ADMINISTRATOR: "all", R.COURSES_MANAGER: "own_activities",
        }.get(role)  # fmt: skip


def test_the_migration_keeps_what_was_edited_and_can_be_undone():
    def cells():
        return set(
            RolePermission.objects.filter(permission_code__in=(P24, CONTACT)).values_list(
                "role__code", "permission_code", "scope"
            )
        )

    loaded = cells()
    before = {(R.TREASURER, P24, "all"), (R.ADMINISTRATOR, P24, "all")}
    migration.unload(django_apps, None)
    assert cells() == before
    # Algú ja havia donat P24 a la secretaria des de l'editor: es deixa, i desfer no la treu.
    RolePermission.objects.create(
        role=Role.objects.get(code=R.SECRETARY), permission_code=P24, scope="all"
    )
    migration.load(django_apps, None)
    assert cells() == loaded
    version = PermissionMatrixVersion.objects.get(note=migration.NOTE)
    assert {c["permission"] for c in version.diff} == {CONTACT} and len(version.diff) == 3
    migration.unload(django_apps, None)
    assert cells() == before | {(R.SECRETARY, P24, "all")}


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_only_the_roles_with_the_permission_get_in(make_admin, role):
    response = client_for(make_admin(role)).get(URL)
    assert response.status_code == (200 if role in WITH_P24 else 404)


def test_the_route_is_declared_and_the_old_address_leads_to_the_new_one(make_admin):
    assert "administration:non_members" in ROUTES and URL == "/gestio/no-socis/"
    old = "/gestio/socis/sense-fitxa/"
    response = client_for(make_admin(R.SECRETARY)).get(old)
    assert response.status_code == 302 and response["Location"] == URL
    assert client_for(make_admin(R.COURSES_MANAGER)).get(old).status_code == 404


def test_a_personal_account_is_sent_to_the_admin_login(personal_account):
    response = client_for(personal_account, area=AREA_PERSONAL).get(URL)
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("administration:login"))


def test_it_lists_name_email_joining_date_and_what_is_owed(make_admin):
    debtor = person("Núria", "Coll", contact_email="nuria.coll@example.org")
    Person.objects.filter(pk=debtor.pk).update(
        created_at=timezone.make_aware(datetime.datetime(2026, 12, 9, 0, 30))
    )
    owe(debtor, 6000)
    owe(debtor, 1500, Charge.Status.RETURNED)  # un retornat també es deu
    owe(debtor, 700, Charge.Status.PAID)
    charges.cancel(owe(debtor, 800), "Motiu inventat de proves", by=SYSTEM)
    html = page(make_admin(R.SECRETARY))
    for text in ("Núria Coll", "nuria.coll@example.org", "09/12/2026", "75,00\xa0€ pendents"):
        assert has(html, text) is True
    Charge.objects.filter(person=debtor).update(status=Charge.Status.PAID)
    html = page(make_admin(R.TREASURER))
    assert has(html, " pendents</span>") is False and has(html, "Al dia</span>") is True


def test_a_person_with_a_member_file_is_not_listed_whatever_its_status(make_admin):
    for number, status in enumerate(Member.Status.values, start=1954):
        make_member(number, "Soci", f"Estat{status.title()}", status=status)
    assert has(page(make_admin(R.TREASURER)), "Soci Estat") is False


def test_a_person_with_a_pending_or_active_account_but_no_member_file_is_listed(make_admin):
    pending = person("Pau", "Pendent", origin="web")
    Account.objects.create_personal(
        pending, "pau.pendent@example.org", "contrasenya-de-proves-1954"
    )
    active = person("Anna", "Activa", origin="web")
    account = Account.objects.create_personal(active, "anna.activa@example.org")
    account.status = Account.Status.ACTIVE
    account.save()
    html = page(make_admin(R.TREASURER))
    assert has(html, "Pau Pendent") and has(html, "Anna Activa")


def test_an_anonymised_person_shows_only_its_reference_and_a_technical_one_is_left_out(
    make_admin,
):
    gone = person(
        "Jordi", "Esborrat", contact_email="jordi.esborrat@example.org", phone="600000000"
    )
    Person.objects.filter(pk=gone.pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0042"
    )
    technical = person("Compte", "Tècnic", origin="technical")
    html = page(make_admin(R.TREASURER))
    assert has(html, "A-0042") is True
    for hidden in ("Jordi", "jordi.esborrat", "600000000", technical.first_name):
        assert has(html, hidden) is False


def test_p1118_who_has_an_administrator_account_is_not_listed(make_admin):
    """Ni el compte actiu ni el desactivat, encara que la persona també tingui compte personal."""
    current, former = make_admin(R.TREASURER), make_admin(R.SECRETARY)
    names = {current: "Gestió Inventada", former: "Antiga Inventada"}
    for account, name in names.items():
        first, last = name.split()
        Person.objects.filter(pk=account.person_id).update(first_name=first, last_name=last)
    Account.objects.create_personal(former.person, "antiga@example.org")
    Account.objects.filter(pk=former.pk).update(status=Account.Status.DISABLED)
    person("Clara", "Convidada")
    html = page(current)
    assert has(html, "Clara Convidada") is True
    for name in names.values():
        assert has(html, name) is False


def test_it_never_shows_what_the_permission_does_not_cover(make_admin):
    person(
        "Marta", "Prova", contact_email="marta.prova@example.org", phone="611111111",
        address="Carrer Inventat 1", id_document_type="dni", id_document_number="00000000T",
        birth_date=datetime.date(1990, 5, 17),
    )  # fmt: skip
    html = page(make_admin(R.ADMINISTRATOR))
    assert has(html, "Marta Prova") is True
    for hidden in ("00000000T", "17/05/1990", "1990", "611111111", "Carrer Inventat"):
        assert has(html, hidden) is False


def test_the_list_is_paginated(make_admin):
    for n in range(55):
        person(f"Persona{n:02d}", "Convidada")
    admin = make_admin(R.TREASURER)
    assert has(page(admin), "Pàgina 1 de 2") is True
    second = client_for(admin).get(URL, {"pagina": 2})
    assert second.status_code == 200


# --- La barra: cerca, filtres i ordre (ENC-120) ---------------------------------------------------


@pytest.fixture
def people():
    """Tres no socis: qui deu i no té compte, qui deu i en té, i qui no deu res."""
    rows = [
        person("Òscar", "Vilanova", contact_email="oscar@example.org"),
        person("Dolors", "Arnau", contact_email="dolors.arnau@example.org"),
        person("Quim", "Mas", contact_email="quim@example.org"),
    ]
    for day, row in enumerate(rows, start=1):
        Person.objects.filter(pk=row.pk).update(
            created_at=timezone.make_aware(datetime.datetime(2026, 10, day, 12))
        )
    owe(rows[0], 4000)
    owe(rows[1], 9000)
    Account.objects.create_personal(rows[1], "dolors.arnau@example.org")
    return rows


@pytest.mark.parametrize(
    ("asked", "expected"),
    [
        ({}, ["Quim Mas", "Dolors Arnau", "Òscar Vilanova"]),  # la més recent, primer
        ({"ordre": "nom"}, ["Dolors Arnau", "Quim Mas", "Òscar Vilanova"]),
        ({"ordre": "-pagaments"}, ["Dolors Arnau", "Òscar Vilanova", "Quim Mas"]),
        ({"ordre": "phone"}, ["Quim Mas", "Dolors Arnau", "Òscar Vilanova"]),  # no hi és
        ({"pagaments": "pendents"}, ["Dolors Arnau", "Òscar Vilanova"]),
        ({"pagaments": "al-dia"}, ["Quim Mas"]),
        ({"sense_compte": "on"}, ["Quim Mas", "Òscar Vilanova"]),
        ({"sense_compte": "on", "pagaments": "pendents"}, ["Òscar Vilanova"]),
        ({"des_de": "2026-10-02", "fins_a": "2026-10-02"}, ["Dolors Arnau"]),
        ({"q": "oscar"}, ["Quim Mas", "Dolors Arnau", "Òscar Vilanova"]),  # a l'adreça, no busca
    ],
)
def test_filters_and_order(make_admin, people, asked, expected):
    assert names(client_for(make_admin(R.SECRETARY)).get(URL, asked)) == expected


def test_the_search_finds_the_name_or_the_email_and_never_an_anonymised_person(make_admin, people):
    Person.objects.filter(pk=people[2].pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0042", first_name="A-0042", last_name=""
    )
    client = client_for(make_admin(R.SECRETARY))
    assert names(client.post(URL, {"q": "OSCAR vila"})) == ["Òscar Vilanova"]
    assert names(client.post(URL, {"q": "arnau@example"})) == ["Dolors Arnau"]
    assert names(client.post(URL, {"q": "A-0042"})) == []


def test_without_an_account_is_the_same_as_in_the_guest_links_screen(make_admin, people):
    """ENC-140 (6): per a qui té un càrrec pendent, el filtre diu el mateix que aquella llista."""
    asked = {"sense_compte": "on", "pagaments": "pendents"}
    found = names(client_for(make_admin(R.SECRETARY)).get(URL, asked))
    assert found == [str(charge.person) for charge in guest_links.manageable_charges()]


def test_the_list_makes_no_query_per_row(make_admin):
    client = client_for(make_admin(R.SECRETARY))

    def queries():
        with CaptureQueriesContext(connection) as captured:
            assert client.get(URL).status_code == 200
        return len(captured)

    owe(person("Núria", "Coll"), 1000)
    few = queries()
    for n in range(8):
        owe(person("Convidat", f"Prova{n}"), 1000)
    assert queries() == few
