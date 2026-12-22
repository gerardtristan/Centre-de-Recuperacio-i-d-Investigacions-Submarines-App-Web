"""ENC-045: «Ja en tinc una» en nom d'una altra persona (T-M06-08; RN-M06-14; CA-M06-12; LC3). La
persona es tria amb el selector del 00, i només una que la cerca ha ensenyat. Les regles tenen les
seves proves a `test_declare.py`. Només dades inventades."""

import datetime
import html

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Charge, Person, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences import services
from apps.licences.models import Licence
from apps.members.tests.test_roster import make_member

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:licences")
URL = reverse("administration:licences_declare")
SEARCH = reverse("administration:licences_declare_person_search")


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    return lambda role: login_as(make_admin(role), AREA_ADMIN)


@pytest.fixture
def anna():
    return make_member(3001, last="Vila Inventada").person


def data(person, licence_type, **extra):
    expires = timezone.localdate() + datetime.timedelta(days=90)
    return {"persona": person.pk, "tipus": licence_type.pk, "numero": "CAT-12345",
            "venciment": expires.isoformat(), **extra}  # fmt: skip


def text(response):
    return html.unescape(main_of(response.content.decode()))


def test_the_secretary_registers_it_from_the_list_without_any_charge(as_role, anna, annual):
    client = as_role(R.SECRETARY)
    assert f'href="{URL}"' in main_of(client.get(LIST).content.decode())
    assert "Vila Inventada" not in text(client.get(URL))  # cap persona abans de cercar
    found = html.unescape(client.post(SEARCH, {"q": "vila"}).content.decode())
    assert "Anna Vila Inventada" in found and "3001" in found and "@" not in found
    response = client.post(URL, data(anna, annual), follow=True)
    assert "Llicència registrada" in text(response)
    licence = Licence.objects.get()
    assert (licence.person, licence.status, licence.origin) == (anna, "active", "external")
    assert licence.charge is None and not Charge.objects.exists()
    entry = AuditEntry.objects.get(action=services.ACTION_DECLARED)
    assert entry.actor_account.person_id != anna.pk


def test_only_a_person_the_search_has_shown_can_be_chosen(as_role, anna, annual):
    """L'id l'envia el navegador: escrit a mà, se saltaria la cerca, el seu límit i el registre."""
    client = as_role(R.SECRETARY)
    client.post(SEARCH, {"q": "vila"})
    other = Person.objects.create(first_name="Nil", last_name="Convidat Inventat", origin="web")
    for wrong in (other.pk, 0, "", "x"):
        page = text(client.post(URL, data(anna, annual, persona=wrong)))
        assert "Tria la persona de la llista de la cerca." in page
        assert "Convidat Inventat" not in page
    assert not Licence.objects.exists()


def test_the_rules_of_the_service_reach_the_screen_and_keep_the_person(as_role, anna, annual):
    client = as_role(R.SECRETARY)
    client.post(SEARCH, {"q": "vila"})
    page = text(client.post(URL, data(anna, annual, venciment="2020-01-01")))
    assert "La data de la llicència no pot ser passada." in page and "Vila Inventada" in page
    Licence.objects.create(
        person=anna, licence_type=annual, validity_rule=annual.validity_rule, status="active",
        origin="imported_m01", starts_on=timezone.localdate(), expires_on=None,
        expiry_confirmed=False,
    )  # fmt: skip
    page = text(client.post(URL, data(anna, annual)))  # ENC-028: no es registra dues vegades
    assert "«Per confirmar»" in page and "de dalt" not in page
    assert Licence.objects.count() == 1


@pytest.mark.parametrize("role", [R.COURSES_MANAGER, R.TREASURER, R.ADMINISTRATOR, R.PRESIDENT])
def test_the_other_roles_with_lc3(as_role, role):
    assert as_role(role).get(URL).status_code == 200


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.EQUIPMENT_MANAGER, R.BOARD])
def test_without_lc3_not_found_and_the_search_is_denied(as_role, anna, annual, role):
    client = as_role(role)
    assert client.get(URL).status_code == 404
    assert client.post(URL, data(anna, annual)).status_code == 404
    assert client.post(SEARCH, {"q": "vila"}).status_code == 403
    assert not Licence.objects.exists()


def test_a_role_that_loses_lc3_loses_the_link_and_the_page(as_role):
    RolePermission.objects.filter(
        role__code=R.SECRETARY, permission_code=services.DECLARE_PERMISSION
    ).delete()
    client = as_role(R.SECRETARY)
    assert URL not in main_of(client.get(LIST).content.decode())
    assert client.get(URL).status_code == 404
