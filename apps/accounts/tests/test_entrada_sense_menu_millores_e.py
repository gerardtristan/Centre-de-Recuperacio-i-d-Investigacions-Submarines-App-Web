"""MILLORES E (continuació de la A1): les pantalles d'alta, de recuperació i d'entrada amb correu
tampoc no pinten cap menú ni barra lateral si hi ha una sessió oberta d'una altra àrea (o de la
mateixa, quan no redirigeixen). Només es veu l'aspecte; la sessió oberta no es toca. Només dades
inventades."""

import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

MENU_MARKERS = (
    'id="barra-lateral"',
    "amb-barra-lateral",
    "data-solapes",
    'class="navegacio-compte"',
    "data-ramillete",
    'class="sortida"',
)
URLS = [
    "accounts:email_login_request",
    "accounts:email_login",
    "accounts:signup",
    "accounts:password_reset_request",
    "accounts:password_reset",
    "accounts:invitation",
    "accounts:verify_email",
    "accounts:resend_verification",
]


def assert_no_menu(response):
    """Una pàgina que redirigeix (T-DX-225) no pinta res; la que es pinta, sense menú."""
    if response.status_code == 302:
        return
    assert response.status_code in (200, 503)  # 503: «crea el compte» sense textos legals vigents
    html = response.content.decode()
    for marker in MENU_MARKERS:
        assert marker not in html, marker


@pytest.fixture(autouse=True)
def _email_login_on(settings):
    settings.PERSONAL_EMAIL_LOGIN_ENABLED = True


@pytest.mark.parametrize("name", URLS)
def test_without_a_session_there_is_no_menu(client, name):
    assert_no_menu(client.get(reverse(name)))


@pytest.mark.parametrize("name", URLS)
def test_with_an_admin_session_there_is_no_menu(login_as, admin_account, name):
    client = login_as(admin_account, "admin")
    assert_no_menu(client.get(reverse(name)))
    assert client.get(reverse("administration:home")).status_code == 200  # la sessió no es toca


@pytest.mark.parametrize("name", URLS)
def test_with_a_member_session_there_is_no_menu(login_as, personal_account, name):
    client = login_as(personal_account, "personal")
    assert_no_menu(client.get(reverse(name)))
    assert client.get(reverse("core:home")).status_code == 200  # la sessió no es toca
