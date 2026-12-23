"""Inscripció d'un soci des de l'àrea personal (T-M02-11; CA-M02-06, 12, 13, 28 i 29). El servei
té les seves proves a `test_enrolment.py`. Només dades inventades."""

import html

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities.models import Enrolment
from apps.core import consents
from apps.core.models import AuditEntry, LegalText, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_member, a_personal_account, an_open_outing, an_outing

pytestmark = pytest.mark.django_db


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


def url(activity):
    return reverse("activities:member_enrol", args=[activity.pk])


def page(client, activity):
    return html.unescape(client.get(url(activity)).content.decode())


def test_ca_m02_06_a_member_sees_the_member_price_enrols_and_goes_to_pay(login_as, manager):
    outing = an_open_outing(manager, price_member_cents=4500, price_non_member_cents=6000)
    account = a_member()
    client = login_as(account, AREA_PERSONAL)
    assert "Preu de soci" in page(client, outing) and "45,00" in page(client, outing)
    response = client.post(url(outing))
    row = Enrolment.objects.get()
    assert (row.person, row.channel, row.price_cents) == (account.person, "account", 4500)
    assert response.status_code == 302
    assert response["Location"] == reverse("payments:charge", args=[row.charge_id])
    assert "La teva inscripció: Pendent de pagament." in page(client, outing)
    assert client.post(url(outing)).status_code == 200  # una de viva per persona
    assert Enrolment.objects.count() == 1


def test_ca_m02_28_a_blocking_requirement_shows_and_nothing_is_sent(login_as, manager):
    outing = an_open_outing(manager, licence_required=True, requirements_mode="block")
    client = login_as(a_member(), AREA_PERSONAL)
    text = page(client, outing)
    assert "No compleixes" in text and "Inscriu-me" not in text
    assert client.post(url(outing)).status_code == 200
    assert not Enrolment.objects.exists()


def test_ca_m02_29_a_warning_lets_enrol_and_stays_on_the_enrolment(login_as, manager):
    outing = an_open_outing(manager, licence_required=True, requirements_mode="warn")
    client = login_as(a_member(), AREA_PERSONAL)
    assert "Es revisarà" in page(client, outing)
    client.post(url(outing))
    assert Enrolment.objects.get().requirements_warning


def test_non_public_activity_is_not_found(login_as, manager):
    client = login_as(a_member(), AREA_PERSONAL)
    assert client.get(url(an_outing(manager))).status_code == 404


def test_t_m07_36_the_box_to_say_no_is_recorded(login_as, manager):
    from apps.website import clients

    outing = an_open_outing(manager)
    account = a_member()
    text = LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")
    consents.grant_accepted(account.person, text, channel="web")
    client = login_as(account, AREA_PERSONAL)
    assert "No vull rebre informació d'activitats del C.R.I.S." in page(client, outing)
    client.post(url(outing), {clients.FIELD: "on"})
    assert Enrolment.objects.exists() and clients.objected(account.login)
    assert not consents.has_consent(account.person, "newsletter")  # P-1076 A (decisió 130)


# --- T-M02-63: el no soci amb compte i la data de naixement (RN-M02-35; P-458, decisió 115) -------


def test_t_m02_63_a_non_member_without_a_birth_date_is_asked_for_it(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    account = a_personal_account()
    client = login_as(account, AREA_PERSONAL)
    text = page(client, outing)
    assert 'name="birth_date"' in text and 'autocomplete="bday"' in text
    response = client.post(url(outing))
    assert "Escriu la data de naixement." in html.unescape(response.content.decode())
    assert not Enrolment.objects.exists()


def test_t_m02_63_a_too_young_non_member_is_not_enrolled_and_the_date_is_not_saved(
    login_as, manager
):
    outing = an_open_outing(manager, open_to_non_members=True, min_age=18)  # comença el 14/06/2027
    account = a_personal_account()
    client = login_as(account, AREA_PERSONAL)
    response = client.post(url(outing), {"birth_date": "2009-06-15"})
    assert (
        "com a mínim 18 anys el dia que comença" in response.context["form"].errors["birth_date"][0]
    )
    assert not Enrolment.objects.exists()
    assert Person.objects.get(pk=account.person_id).birth_date is None


def test_t_m02_63_on_the_birthday_the_date_is_saved_through_the_core_service(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=True, min_age=18)
    account = a_personal_account()
    client = login_as(account, AREA_PERSONAL)
    assert client.post(url(outing), {"birth_date": "2009-06-14"}).status_code == 302
    assert Enrolment.objects.get().person_id == account.person_id
    assert Person.objects.get(pk=account.person_id).birth_date.isoformat() == "2009-06-14"
    entry = AuditEntry.objects.get(action="persons.birth_date_set")
    assert "2009" not in str(entry.details)  # el registre diu d'on ve, mai la data


def test_t_m02_63_a_returning_guest_uses_the_stored_date(login_as, manager):
    outing = an_open_outing(manager, open_to_non_members=True, min_age=18)
    account = a_personal_account()
    Person.objects.filter(pk=account.person_id).update(birth_date="2009-06-15")
    client = login_as(account, AREA_PERSONAL)
    assert 'name="birth_date"' not in page(client, outing)
    response = client.post(url(outing))
    assert "com a mínim 18 anys" in html.unescape(response.content.decode())
    assert response.context["form"].non_field_errors()
    assert not Enrolment.objects.exists()
    Person.objects.filter(pk=account.person_id).update(birth_date="2009-06-14")
    assert client.post(url(outing)).status_code == 302


def test_t_m02_63_a_member_is_not_asked_for_the_birth_date(login_as, manager):
    outing = an_open_outing(manager)
    assert 'name="birth_date"' not in page(login_as(a_member(), AREA_PERSONAL), outing)
