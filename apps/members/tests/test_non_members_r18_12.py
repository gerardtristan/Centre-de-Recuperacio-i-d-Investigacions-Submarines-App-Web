"""R18-12 (P-1108; RN-M01-109; decisió 126): el llistat de només lectura de les persones sense fitxa
de soci (alumnes, convidats, llicències d'un dia), sota un permís nou i editable. Nom, correu,
activitats i pagaments; res més (cap document, cap data de naixement). No és un tipus de soci.
Dades inventades."""

# ruff: noqa: F811

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_PERSONAL
from apps.activities.models import Enrolment
from apps.activities.tests.helpers import a_course
from apps.core import audit, charges
from apps.core.models import PermissionMatrixVersion, Person, Role, RolePermission
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.models import Member
from apps.members.permissions import P24, ROUTES
from apps.members.tests.test_roster import make_member
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
URL = reverse("administration:non_members")
SYSTEM = audit.system("proves-r18-12")
WITH_P24 = {R.TREASURER, R.ADMINISTRATOR}
MANAGEMENT_ROLES = [code for code in R.values if code not in ("member", "visitor", "guest")]


def person(first, last, *, origin="guest", **fields):
    return Person.objects.create(first_name=first, last_name=last, origin=origin, **fields)


def page(account):
    response = client_for(account).get(URL)
    assert response.status_code == 200
    return main_of(response.content.decode())


def has(html, text):
    """`in` amb un booleà: una fallada no fa que pytest comparï pàgines senceres."""
    return text in html


def test_the_permission_is_a_new_editable_one_for_the_treasurer_and_the_administrator():
    permission = CATALOG[P24]
    assert permission.ref == "P24"  # P23 ja és el dels terminis (`members.fees.edit_instalments`)
    assert not permission.protected and permission.touches_personal_data
    assert dict(permission.initial) == {R.TREASURER: "all", R.ADMINISTRATOR: "all"}
    stored = RolePermission.objects.filter(permission_code=P24)
    assert {cell.role.code for cell in stored} == WITH_P24
    assert PermissionMatrixVersion.objects.filter(diff__0__permission=P24).exists()


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_only_the_roles_with_the_permission_get_in(make_admin, role):
    response = client_for(make_admin(role)).get(URL)
    assert response.status_code == (200 if role in WITH_P24 else 404)


def test_the_route_is_declared_and_read_only(make_admin):
    assert "administration:non_members" in ROUTES
    assert client_for(make_admin(R.TREASURER)).post(URL).status_code == 405
    assert (
        client_for(make_admin(R.SECRETARY)).post(URL).status_code == 404
    )  # sense permís: «no trobat»


def test_a_personal_account_is_sent_to_the_admin_login(personal_account):
    response = client_for(personal_account, area=AREA_PERSONAL).get(URL)
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("administration:login"))


def test_it_lists_name_email_activities_and_payments_of_a_person_without_a_member_file(make_admin):
    guest = person("Núria", "Coll", contact_email="nuria.coll@example.org")
    activity = a_course(make_admin(R.COURSES_MANAGER), title="Curs d'iniciació (prova)")
    Enrolment.objects.create(
        activity=activity,
        person=guest,
        status=Enrolment.Status.CONFIRMED,
        channel=Enrolment.Channel.GUEST,
        price_kind=Enrolment.PriceKind.NON_MEMBER,
        price_cents=6000,
        created_at=timezone.now(),
    )
    charges.create_charge(
        guest, kind="fee", amount_cents=6000, concept="Inscripció al curs (prova)",
        origin="activities", by=SYSTEM,
    )  # fmt: skip
    html = page(make_admin(R.TREASURER))
    for text in ("Núria Coll", "nuria.coll@example.org", "Curs d&#x27;iniciació (prova)"):
        assert has(html, text) is True
    assert has(html, "Inscripció al curs (prova)") and has(html, "60,00\xa0€")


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
