"""ENC-133 (decisió 134; 052): «Afegeix una llicència» de la fitxa del soci obre el formulari del
06 («Ja en té una», LC3) amb la persona de la fitxa. El tipus surt del catàleg actiu, en desar es
torna a la fitxa amb la llicència, un registre antic no es toca i, des de la fitxa, ni es gasta
cap cerca de persones ni se'n pot triar cap altra. L'adreça antiga té la seva prova a
`apps/members/tests/test_licences.py`. Només dades inventades."""

import datetime
import html

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core import events as core_events
from apps.core.models import AuditEntry, Event, Person, Role
from apps.core.permission_catalog import SCOPE_READ
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences import declare_views, types
from apps.licences.models import Licence, LicenceType
from apps.members import services as people
from apps.members.models import LicenceRecord
from apps.members.tests.test_member_edit import give
from apps.members.tests.test_roster import make_member, remove_permission

pytestmark = pytest.mark.django_db
R = Role.Code
FORM = reverse("administration:licences_declare")
SEARCH = reverse("administration:licences_declare_person_search")
PRICES = reverse("administration:licences_prices")
EXPIRES = timezone.localdate() + datetime.timedelta(days=90)


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    return lambda role, **kwargs: login_as(make_admin(role, **kwargs), AREA_ADMIN)


@pytest.fixture
def anna():
    return make_member(3001, last="Vila Inventada")


def file(member):
    return reverse("administration:member_detail", args=[member.pk])


def form(member):
    return f"{FORM}?soci={member.pk}"


def data(licence_type, **extra):
    return {"tipus": licence_type.pk, "numero": "CAT-12345", "venciment": EXPIRES.isoformat(),
            **extra}  # fmt: skip


def text(response):
    return html.unescape(main_of(response.content.decode()))


# --- Criteri 1: el tipus, del catàleg actiu, i «Afegeix-ne un de nou» amb LC8 -----------------


def test_the_type_is_chosen_from_the_active_catalogue(as_role, anna, annual):
    retired = LicenceType.objects.create(
        name="Tipus retirat (inventat)", category="amateur", validity_rule="calendar_year",
        active=False,
    )  # fmt: skip
    client = as_role(R.SECRETARY)
    page = text(client.get(form(anna)))
    assert "Aficionat anual (inventat)" in page and "Tipus retirat (inventat)" not in page
    assert 'name="licence_type"' not in client.get(form(anna)).content.decode()  # cap text lliure
    assert client.post(form(anna), data(retired)).status_code == 200  # no és a la llista
    assert not Licence.objects.exists()


def test_add_a_new_type_is_only_offered_with_lc8(as_role, anna, annual):
    assert PRICES not in text(as_role(R.SECRETARY).get(form(anna)))  # la secretaria no té LC8
    give(R.SECRETARY, types.PERMISSION, SCOPE_READ)  # «Cons.» veu els tipus, però no n'afegeix
    assert PRICES not in text(as_role(R.SECRETARY).get(form(anna)))
    page = as_role(R.ADMINISTRATOR).get(form(anna)).content.decode()
    assert f'href="{PRICES}"' in main_of(page) and "Afegeix-ne un de nou" in page
    assert f'href="{PRICES}"' in main_of(as_role(R.ADMINISTRATOR).get(FORM).content.decode())


# --- Criteris 2 i 4: es torna a la fitxa, la llicència hi surt i el registre antic no canvia --


def test_saving_returns_to_the_file_with_the_licence_and_the_old_record_untouched(
    as_role, anna, annual
):
    old = LicenceRecord.objects.create(
        member=anna, licence_type="Anual FECDAS (text antic)", source="cluber",
        issued_on=datetime.date(2025, 1, 15), expires_on=datetime.date(2025, 12, 31),
    )  # fmt: skip
    before = LicenceRecord.objects.filter(pk=old.pk).values().get()
    client = as_role(R.SECRETARY)
    assert f'href="{form(anna)}"' in main_of(client.get(file(anna)).content.decode())
    page = text(client.get(form(anna)))
    assert "Anna Vila Inventada" in page and "Soci 3001" in page
    response = client.post(form(anna), data(annual))
    assert response.status_code == 302 and response["Location"] == file(anna) + "?obre=llicencia"
    licence = Licence.objects.get()
    assert (licence.person, licence.status, licence.origin) == (anna.person, "active", "external")
    page = text(client.get(file(anna)))
    assert "Llicència registrada" in page
    assert "Aficionat anual (inventat)" in page and EXPIRES.strftime("%d/%m/%Y") in page
    copy = LicenceRecord.objects.get(licence_ref=licence.pk)
    assert (copy.member, copy.source, copy.expires_on) == (anna, "licences", EXPIRES)
    # Criteri 4: el registre antic és el mateix, i es continua veient a la fitxa.
    assert LicenceRecord.objects.filter(pk=old.pk).values().get() == before
    assert LicenceRecord.objects.count() == 2 and "Anual FECDAS (text antic)" in page
    # Després, la cua torna a lliurar el mateix esdeveniment: cap còpia de més.
    issued = Event.objects.get(name=core_events.LICENCE_ISSUED, payload__licence=licence.pk)
    core_events.deliver(issued.pk)
    assert LicenceRecord.objects.count() == 2


def test_a_delivery_that_fails_does_not_lose_the_licence(as_role, anna, annual, monkeypatch):
    def fail(event_id):
        raise core_events.DeliveryFailed("members.licence_copy")

    monkeypatch.setattr(declare_views.core_events, "deliver", fail)
    response = as_role(R.SECRETARY).post(form(anna), data(annual))
    assert response["Location"] == file(anna) + "?obre=llicencia" and Licence.objects.count() == 1


# --- Criteri 5: ni gasta la cerca de persones ni deixa triar-ne una altra ---------------------


def test_from_the_file_no_search_is_spent_and_nobody_else_can_be_chosen(as_role, anna, annual):
    other = make_member(3002, "Berta", "Pons Inventada").person
    client = as_role(R.SECRETARY)
    page = client.get(form(anna)).content.decode()
    assert 'name="persona"' not in page and SEARCH not in page  # cap selector
    assert "Pons Inventada" not in page
    client.post(form(anna), data(annual, persona=other.pk))  # un id escrit a mà no compta
    assert Licence.objects.get().person == anna.person
    searches = (people.PEOPLE_SEARCHED, people.PEOPLE_SEARCH_REFUSED)
    assert not AuditEntry.objects.filter(action__in=searches).exists()
    assert declare_views.SHOWN_PEOPLE not in client.session


def test_the_search_form_still_wants_a_person_from_the_search(as_role, anna, annual):
    """Sense `soci` a l'adreça, el formulari és el d'abans: la persona, només de la cerca."""
    client = as_role(R.SECRETARY)
    page = text(client.post(FORM, data(annual, persona=anna.person_id)))
    assert "Tria la persona de la llista de la cerca." in page and not Licence.objects.exists()


# --- Al servidor: la fitxa es torna a comprovar ------------------------------------------------


@pytest.mark.parametrize("role", [R.COURSES_MANAGER, R.PRESIDENT])
def test_with_lc3_but_without_the_file_not_found(as_role, anna, annual, role):
    """LC3 sense P4: poden registrar-ne amb la cerca, però no arribar-hi per una fitxa."""
    client = as_role(role)
    assert client.get(FORM).status_code == 200
    assert client.get(form(anna)).status_code == 404
    assert client.post(form(anna), data(annual)).status_code == 404
    assert not Licence.objects.exists()


def test_a_role_that_loses_the_file_loses_the_way(as_role, anna, annual):
    remove_permission(R.SECRETARY, "members.list")
    client = as_role(R.SECRETARY)
    assert client.post(form(anna), data(annual)).status_code == 404
    assert not Licence.objects.exists()


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.EQUIPMENT_MANAGER, R.BOARD])
def test_without_lc3_not_found(as_role, anna, annual, role):
    client = as_role(role)
    assert client.get(form(anna)).status_code == 404
    assert client.post(form(anna), data(annual)).status_code == 404
    assert not Licence.objects.exists()


@pytest.mark.parametrize("wrong", ["999999", "", "x", "-1", "1 OR 1=1", "9" * 40])
def test_a_file_that_does_not_exist_is_not_found(as_role, annual, wrong):
    client = as_role(R.SECRETARY)
    assert client.get(f"{FORM}?soci={wrong}").status_code == 404
    assert client.post(f"{FORM}?soci={wrong}", data(annual)).status_code == 404
    assert not Licence.objects.exists()


def test_an_anonymised_person_gets_no_link_and_no_licence(as_role, anna, annual):
    Person.objects.filter(pk=anna.person_id).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0001"
    )
    client = as_role(R.SECRETARY)
    assert form(anna) not in client.get(file(anna)).content.decode()
    assert client.post(form(anna), data(annual)).status_code == 404
    assert not Licence.objects.exists()


def test_the_own_member_is_refused_and_recorded(as_role, anna, annual):
    """S-M01-22: ningú no canvia la llicència del seu propi soci des de l'administració."""
    client = as_role(R.SECRETARY, person=anna.person)
    page = text(client.get(file(anna)))
    assert "És el teu soci" in page and form(anna) not in client.get(file(anna)).content.decode()
    assert client.post(form(anna), data(annual)).status_code == 404
    assert not Licence.objects.exists()
    attempt = AuditEntry.objects.filter(action=people.OWN_MEMBER_REJECTED).first()
    assert attempt is not None and attempt.target_id == str(anna.pk)


def test_lc3_and_the_file_are_enough_without_p19(as_role, anna, annual):
    """El registre antic (P19) no hi té res a veure: n'hi ha prou amb LC3 i veure la fitxa."""
    remove_permission(R.SECRETARY, "members.licence_record.manage")
    assert (
        as_role(R.SECRETARY).post(form(anna), data(annual))["Location"]
        == file(anna) + "?obre=llicencia"
    )
    assert Licence.objects.get().person == anna.person


def test_the_treasurer_adds_from_the_file_with_lc3(as_role, anna, annual):
    """Abans calia P19 sencer; ara, LC3 i veure la fitxa. El tresorer té P19 «Cons.», LC3 i P4."""
    client = as_role(R.TREASURER)
    assert f'href="{form(anna)}"' in main_of(client.get(file(anna)).content.decode())
    assert client.post(form(anna), data(annual))["Location"] == file(anna) + "?obre=llicencia"
    assert Licence.objects.get().person == anna.person
