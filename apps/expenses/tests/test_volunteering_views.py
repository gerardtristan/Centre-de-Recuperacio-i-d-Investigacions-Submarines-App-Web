"""ENC-009 (e), D-22: la pantalla «Hores de voluntariat» (MG13; RN-M09-21). Per funció, mai per
persona, i sense valor en euros. Sense MG13, «no trobat». Només dades inventades."""

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Department, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses import volunteering
from apps.expenses.models import VolunteerHours

pytestmark = pytest.mark.django_db
R = Role.Code
URL = "/gestio/despeses/voluntariat/"


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    def login(role):
        return login_as(make_admin(role), AREA_ADMIN)

    return login


def form(**extra):
    return {
        "date": "2026-10-15",
        "hours": "3,5",
        "role_label": "Patró de l'embarcació",
        "department": Department.objects.get(name="General").pk,
        "description": "Sortida a les Medes",
        **extra,
    }


def test_the_route_is_the_planned_one():
    assert reverse("administration:volunteer_hours") == URL


def test_the_treasurer_records_hours_by_role_without_names(as_role):
    client = as_role(R.TREASURER)
    html = main_of(client.get(URL).content.decode())
    assert "mai el nom" in html and "Cap hora registrada." in html

    response = client.post(URL, form())
    assert response.status_code == 303
    entry = VolunteerHours.objects.get()
    assert (entry.hours, entry.role_label) == (Decimal("3.50"), "Patró de l'embarcació")
    assert AuditEntry.objects.filter(action=volunteering.VOLUNTEER_HOURS_RECORDED).count() == 1

    listed = main_of(client.get(URL).content.decode())
    assert "Patró de l&#x27;embarcació" in listed and "3,5" in listed
    assert "€" not in listed  # sense valor en euros (RN-M09-21)


def test_the_form_has_no_field_for_a_person(as_role):
    html = main_of(as_role(R.TREASURER).get(URL).content.decode())
    for name in ("person", "persona", "member", "soci", "name"):
        assert f'name="{name}"' not in html


def test_too_many_hours_are_refused(as_role):
    response = as_role(R.ADMINISTRATOR).post(URL, form(hours="1000"))
    assert response.status_code == 200 and not VolunteerHours.objects.exists()


@pytest.mark.parametrize("role", [R.PRESIDENT, R.BOARD, R.SECRETARY, R.COURSES_MANAGER])
def test_without_mg13_it_is_not_found(as_role, role):
    client = as_role(role)
    assert client.get(URL).status_code == 404
    assert client.post(URL, form()).status_code == 404
    assert not VolunteerHours.objects.exists()
