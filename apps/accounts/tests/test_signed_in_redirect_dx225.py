"""Pàgines de compte o de convidat obertes per un soci que ja ha entrat (T-DX-225; auditoria de
disseny P1-7, error F13).

Ensenyaven «Anar a l'entrada», «Crear el compte» o «Demana un enllaç nou» a qui ja té la sessió
oberta. Ara el porten al seu inici (el butlletí, a «El meu butlletí»). Sense sessió, o amb un
enllaç de convidat que funciona, la pàgina és la de sempre. Només dades inventades.
"""

import pytest
from django.urls import reverse

from apps.core.models import Setting
from apps.core.tests.conftest import make_admin  # noqa: F401
from apps.core.tests.test_guest_links import (  # noqa: F401
    admin,
    charge,
    courses,
    open_link,
    person,
    send,
)
from apps.website import newsletter

pytestmark = pytest.mark.django_db
HOME = reverse("core:home")
PAGES = [
    "accounts:password_reset",
    "accounts:password_reset_request",
    "accounts:invitation",
    "accounts:verify_email",
    "accounts:resend_verification",
    "core:guest",
]


@pytest.fixture(autouse=True)
def newsletter_on():
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)


@pytest.fixture
def member_session(login_as, personal_account):
    return login_as(personal_account, "personal")


@pytest.mark.parametrize("name", PAGES)
def test_a_signed_in_member_goes_to_their_home(member_session, name):
    response = member_session.get(reverse(name))
    assert response.status_code == 302
    assert response["Location"] == HOME


def test_the_guest_payment_pages_end_at_home_too(member_session):
    """`/pagaments/convidat/` (05b) porta a `/convidat/` sense enllaç; d'allà, a l'inici."""
    response = member_session.get(reverse("payments:guest_charge"), follow=True)
    assert response.redirect_chain[-1][0] == HOME


def test_the_newsletter_page_goes_to_my_newsletter(member_session):
    response = member_session.get(reverse("website:newsletter"))
    assert response.status_code == 302
    assert response["Location"] == reverse("website:my_newsletter")


@pytest.mark.parametrize("name", [*PAGES, "website:newsletter"])
def test_without_a_session_the_page_is_the_usual_one(client, name):
    assert client.get(reverse(name)).status_code == 200


def test_an_admin_session_is_not_sent_to_the_member_home(login_as, admin_account):
    client = login_as(admin_account, "admin")
    assert client.get(reverse("accounts:password_reset_request")).status_code == 200


def test_a_working_guest_link_still_opens_for_a_signed_in_member(member_session, admin, charge):  # noqa: F811
    """Un soci pot pagar l'enllaç de convidat d'una altra persona (un fill, per exemple)."""
    _link, token = send(charge, admin)
    response = open_link(member_session, token)
    assert response.status_code == 200
    assert "Curs Open Water" in response.content.decode()


@pytest.fixture
def email_login_on(settings):
    settings.PERSONAL_EMAIL_LOGIN_ENABLED = True


def test_the_email_login_page_sends_a_signed_in_member_home(member_session, email_login_on):
    """R18-01a: «Entra amb un enllaç pel correu» tampoc no és per a qui ja ha entrat."""
    response = member_session.get(reverse("accounts:email_login_request"))
    assert response.status_code == 302
    assert response["Location"] == HOME


def test_the_email_login_page_is_the_usual_one_without_a_session(client, email_login_on):
    assert client.get(reverse("accounts:email_login_request")).status_code == 200


def test_an_admin_session_still_sees_the_email_login_page(login_as, admin_account, email_login_on):
    """L'àrea d'administració és separada: la seva sessió no és la d'un soci."""
    client = login_as(admin_account, "admin")
    assert client.get(reverse("accounts:email_login_request")).status_code == 200
