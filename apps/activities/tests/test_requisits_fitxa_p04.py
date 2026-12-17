"""Requisits abans d'inscriure's (auditoria de disseny, P0-4 i F12; P-987 A, 15/12/2026).

La fitxa pública diu a qui ha entrat quins requisits li falten abans del botó: en mode «avisa» el
botó hi és amb l'avís; en mode «bloqueja» no hi és, i el servidor ho continua rebutjant. Al soci no
se li ofereix «sense ser soci», i una activitat tancada no deixa entrar a la inscripció. Només
dades inventades."""

import html

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities import states
from apps.activities.models import Enrolment
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_member, an_open_outing

pytestmark = pytest.mark.django_db
MEMBER_BUTTON = "Inscriu-te com a soci"
GUEST_BUTTON = "Inscriu-te sense ser soci"
NO_LICENCE = "No consta cap llicència vigent el dia de l'activitat."


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


def detail(client, activity):
    response = client.get(reverse("activities:public_detail", args=[activity.pk]))
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def enrol_url(activity):
    return reverse("activities:member_enrol", args=[activity.pk])


def test_warn_the_page_lists_what_is_missing_before_the_button(client, login_as, manager):
    outing = an_open_outing(
        manager, licence_required=True, requirements_mode="warn", open_to_non_members=True
    )
    page = detail(login_as(a_member(), AREA_PERSONAL), outing)
    assert NO_LICENCE in page and "el responsable ho revisarà" in page
    assert page.index(NO_LICENCE) < page.index(MEMBER_BUTTON)
    assert GUEST_BUTTON not in page  # un soci no s'inscriu com a no soci


def test_block_no_button_and_the_server_still_rejects(client, login_as, manager):
    outing = an_open_outing(manager, licence_required=True, requirements_mode="block")
    client = login_as(a_member(), AREA_PERSONAL)
    page = detail(client, outing)
    assert NO_LICENCE in page and "no t'hi pots inscriure" in page
    assert MEMBER_BUTTON not in page and enrol_url(outing) not in page
    client.post(enrol_url(outing))
    assert not Enrolment.objects.exists()


def test_a_visitor_sees_no_personal_check_and_both_buttons(client, manager):
    outing = an_open_outing(
        manager, licence_required=True, requirements_mode="block", open_to_non_members=True
    )
    page = detail(client, outing)
    assert NO_LICENCE not in page
    assert MEMBER_BUTTON in page and GUEST_BUTTON in page


def test_without_requirements_there_is_no_notice(client, login_as, manager):
    page = detail(login_as(a_member(), AREA_PERSONAL), an_open_outing(manager))
    assert "Requisits que et falten" not in page and MEMBER_BUTTON in page


def test_a_closed_activity_does_not_let_anyone_into_the_enrolment(client, login_as, manager):
    outing = states.close_registration(an_open_outing(manager), by=manager)
    client = login_as(a_member(), AREA_PERSONAL)
    assert enrol_url(outing) not in detail(client, outing)
    response = client.get(enrol_url(outing))
    assert response.status_code == 302
    assert response["Location"] == reverse("activities:public_detail", args=[outing.pk])
    client.post(enrol_url(outing))
    assert not Enrolment.objects.exists()
