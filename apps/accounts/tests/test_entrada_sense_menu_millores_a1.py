"""Les pantalles d'entrada no pinten cap menú i qui ja ha entrat a la mateixa àrea va al seu inici
(MILLORES A1; error molt greu del propietari: «Al iniciar sessió, em surt la barra lateral, i fins i
tot puc entrar»). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.sessions import AUTH_AT_SESSION_KEY

pytestmark = pytest.mark.django_db

MENU_MARKERS = (
    'id="barra-lateral"',  # barra lateral de l'administració
    "amb-barra-lateral",
    "data-solapes",
    'class="navegacio-compte"',  # navegació del soci sense JavaScript
    "data-ramillete",  # navegació de l'àrea del soci
    'class="sortida"',  # «Surt»
)
PERSONAL_LOGIN = reverse("accounts:login")
ADMIN_LOGIN = reverse("administration:login")


def assert_no_menu(response):
    assert response.status_code == 200
    html = response.content.decode()
    for marker in MENU_MARKERS:
        assert marker not in html, marker


@pytest.mark.parametrize("url", [PERSONAL_LOGIN, ADMIN_LOGIN])
def test_the_entry_page_without_a_session_has_no_menu(client, url):
    assert_no_menu(client.get(url))


def test_the_member_entry_with_an_admin_session_has_no_menu_and_keeps_it(login_as, admin_account):
    client = login_as(admin_account, "admin")
    assert_no_menu(client.get(PERSONAL_LOGIN))
    # La sessió d'administració no es toca: l'inici d'administració continua obert.
    assert client.get(reverse("administration:home")).status_code == 200


def test_the_admin_entry_with_a_member_session_has_no_menu_and_keeps_it(login_as, personal_account):
    client = login_as(personal_account, "personal")
    assert_no_menu(client.get(ADMIN_LOGIN))
    assert client.get(reverse("core:home")).status_code == 200


def test_a_member_already_signed_in_goes_to_their_home(login_as, personal_account):
    response = login_as(personal_account, "personal").get(PERSONAL_LOGIN)
    assert response.status_code == 302
    assert response["Location"] == reverse("core:home")


def test_an_admin_already_signed_in_goes_to_the_admin_home(login_as, admin_account):
    response = login_as(admin_account, "admin").get(ADMIN_LOGIN)
    assert response.status_code == 302
    assert response["Location"] == reverse("administration:home")


def test_the_redirect_ignores_next(login_as, admin_account):
    client = login_as(admin_account, "admin")
    response = client.get(ADMIN_LOGIN, {"next": "https://evil.example/"})
    assert response["Location"] == reverse("administration:home")


def test_a_post_with_a_session_of_the_same_area_is_still_checked_as_before(
    login_as, personal_account
):
    """Només la visita (GET) porta a l'inici: enviar el formulari comprova les credencials igual."""
    client = login_as(personal_account, "personal")
    response = client.post(PERSONAL_LOGIN, {"login": "anna@example.org", "password": "incorrecta"})
    assert response.status_code == 200
    assert_no_menu(response)


def test_an_expired_admin_session_shows_the_form_without_menu(login_as, admin_account, client):
    login_as(admin_account, "admin")
    session = client.session
    session[AUTH_AT_SESSION_KEY] = 0  # més de 8 hores des de l'entrada
    session.save()
    assert_no_menu(client.get(ADMIN_LOGIN))


def test_a_login_in_progress_still_reaches_the_totp_step_without_menu(
    client, login_as, admin_account, personal_account
):
    """El pas del TOTP no pinta cap menú (tampoc el de la sessió de soci oberta) i continua
    funcionant: no es toca el flux pendent."""
    from apps.accounts import totp

    totp.start_enrolment(admin_account)
    client.post(ADMIN_LOGIN, {"login": "joan.vila", "password": "contrasenya-de-proves-1954"})
    assert_no_menu(client.get(reverse("administration:totp_enrol")))
    login_as(personal_account, "personal")
    assert_no_menu(client.get(reverse("administration:totp_enrol")))
