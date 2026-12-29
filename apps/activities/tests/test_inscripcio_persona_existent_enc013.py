"""ENC-013 (P-1203 = A, propietari 19/12/2026): a la inscripció presencial, primer es busca la
persona amb el selector del 00; si hi és, s'inscriu amb el seu preu (RN-M02-04) i no se'n crea cap
de nova; si no, el formulari de convidat (T-M02-14). AC5 amb edició, comprovat al servidor. Només
dades inventades."""

import datetime
import html

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Enrolment
from apps.core.models import GuestLink, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_member, an_open_outing, at_the_desk, desk_url

pytestmark = pytest.mark.django_db


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


def search(activity):
    return reverse("administration:activity_desk_person_search", args=[activity.pk])


def enrol(client, activity, person_pk):
    if not person_pk:
        return client.post(desk_url(activity), {"persona": person_pk})
    return at_the_desk(client, activity, person_pk)


def a_guest(email="guest.enc013@example.org", birth_date=datetime.date(1990, 5, 1)):
    return Person.objects.create(
        first_name="Nil", last_name="Convidat Inventat", contact_email=email, origin="guest",
        birth_date=birth_date,
    )  # fmt: skip


def test_an_existing_member_is_enrolled_at_member_price_without_a_new_person(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    member = a_member(account=False)
    people = Person.objects.count()
    response = enrol(login_as(manager, AREA_ADMIN), outing, member.pk)
    assert response.status_code == 303
    row = Enrolment.objects.get()
    assert row.person == member and row.channel == Enrolment.Channel.DESK
    assert row.price_kind == Enrolment.PriceKind.MEMBER
    assert row.price_cents == outing.price_member_cents
    assert Person.objects.count() == people


def test_a_member_can_be_enrolled_at_the_desk_in_a_members_only_activity(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=False)
    client = login_as(manager, AREA_ADMIN)
    page = html.unescape(client.get(desk_url(outing)).content.decode())
    assert search(outing) in page and "Crea un no soci" not in page
    assert "Un no soci nou" not in client.get(desk_url(outing) + "?nou=1").content.decode()
    member = a_member(account=False)
    assert enrol(client, outing, member.pk).status_code == 303
    assert Enrolment.objects.get().person == member


def test_a_non_member_is_refused_in_a_members_only_activity(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=False)
    response = enrol(login_as(manager, AREA_ADMIN), outing, a_guest(birth_date=None).pk)
    assert response.status_code == 200
    assert "només per a socis" in html.unescape(response.content.decode())
    assert not Enrolment.objects.exists()


def test_an_existing_guest_pays_the_non_member_price_and_gets_the_payment_link(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    guest = a_guest()
    assert enrol(login_as(manager, AREA_ADMIN), outing, guest.pk).status_code == 303
    row = Enrolment.objects.get()
    assert row.person == guest and row.price_kind == Enrolment.PriceKind.NON_MEMBER
    assert GuestLink.objects.filter(person=guest, charge=row.charge).count() == 1


def test_a_member_with_a_personal_account_gets_no_guest_link(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    account = a_member()
    assert enrol(login_as(manager, AREA_ADMIN), outing, account.person_id).status_code == 303
    assert not GuestLink.objects.exists()


@pytest.mark.parametrize("value", ["", "abc", "999999"])
def test_an_unknown_or_missing_person_enrols_nobody(login_as, manager, value):
    outing = an_open_outing(manager, open_to_non_members=True)
    response = enrol(login_as(manager, AREA_ADMIN), outing, value)
    assert response.status_code == 200
    assert "Tria la persona" in html.unescape(response.content.decode())
    assert not Enrolment.objects.exists()


def test_an_anonymised_person_cannot_be_chosen(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    gone = a_guest()
    Person.objects.filter(pk=gone.pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-9001"
    )
    assert enrol(login_as(manager, AREA_ADMIN), outing, gone.pk).status_code == 200
    assert not Enrolment.objects.exists()


def test_without_ac5_not_found_and_the_search_is_forbidden(login_as, make_admin, manager):  # noqa: F811
    outing = an_open_outing(manager, open_to_non_members=True)
    member = a_member(account=False)
    # Té AC7 (veu la fitxa) però no AC5.
    client = login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN)
    assert enrol(client, outing, member.pk).status_code == 404
    assert client.post(search(outing), {"q": "Sòcia"}).status_code == 403
    assert not Enrolment.objects.exists()


def test_the_search_shows_only_name_and_number(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    member = a_member("Sòcia", account=False)
    member.contact_email = "socia.enc013@example.org"
    member.phone = "600000000"
    member.save()
    response = login_as(manager, AREA_ADMIN).post(search(outing), {"q": "Sòcia"})
    assert response.status_code == 200
    text = html.unescape(response.content.decode())
    assert "Sòcia Prova" in text and str(member.member.member_number) in text
    assert "socia.enc013@example.org" not in text and "600000000" not in text
    assert response.context["resultats"] == [
        {"id": member.pk, "nom": "Sòcia Prova", "numero": member.member.member_number}
    ]


def test_the_search_needs_a_post(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    assert login_as(manager, AREA_ADMIN).get(search(outing), {"q": "Sòcia"}).status_code == 405
