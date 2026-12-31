"""ENC-175 (decisió 134): quines pantalles es poden obrir dins d'un marc. La prova recorre totes les
rutes: una de nova es queda en `DENY` si no penja del menú de l'administració."""

import re

import pytest
from django.conf import settings
from django.http import HttpResponse
from django.test import RequestFactory
from django.urls import resolve, reverse

from apps.accounts.frames import FrameOptionsMiddleware, can_be_framed
from apps.accounts.security import AREA_PERSONAL
from apps.core import permissions
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_access import _routes
from apps.core.tests.test_guest_links import admin_client

HEADER = "X-Frame-Options"
# Tot el que és entrar, el doble factor, la contrasenya, els rols, els permisos o un compte.
SECURITY = re.compile(
    r"login|logout|totp|passkey|password|security|recover|credential|role|permission|account|"
    r"orphan|invit|signup|verif|email"
)
# Porten una d'aquestes paraules i no són de la seguretat de cap compte.
OTHER_MEANING = {
    "administration:treasury_accounts",  # comptes del banc
}


def header(name, kwargs):
    request = RequestFactory().get(reverse(name, kwargs=kwargs))
    request.resolver_match = resolve(request.path)
    return FrameOptionsMiddleware(lambda _request: HttpResponse())(request)[HEADER]


ROUTES = [(name, kwargs) for name, _view, kwargs in _routes() if name]


def test_every_route_is_closed_unless_it_hangs_from_the_menu():
    headers = {name: header(name, kwargs) for name, kwargs in ROUTES}
    assert set(headers.values()) == {"DENY", "SAMEORIGIN"}
    framed = {name for name, value in headers.items() if value == "SAMEORIGIN"}
    # Res de fora de l'administració: ni la web, ni l'àrea de soci, ni els enllaços de convidat.
    assert {name for name in framed if not name.startswith("administration:")} == set()
    # Ni res de la seguretat d'un compte, encara que pengi d'una altra entrada del menú.
    assert {n for n in framed if SECURITY.search(n)} - OTHER_MEANING == set()
    assert {"administration:payments_list", "administration:member_detail"} <= framed


def test_the_rest_of_the_site_keeps_deny():
    assert settings.X_FRAME_OPTIONS == "DENY"
    # El nostre, a dins (decideix); el de Django, a fora (`DENY` si ningú no ha dit res).
    assert settings.MIDDLEWARE.index(
        "django.middleware.clickjacking.XFrameOptionsMiddleware"
    ) < settings.MIDDLEWARE.index("apps.accounts.frames.FrameOptionsMiddleware")
    assert not can_be_framed(None)  # una adreça que no existeix


@pytest.mark.django_db
def test_no_framed_screen_asks_to_manage_accounts(make_admin, monkeypatch):  # noqa: F811
    """No es mira el nom de la ruta, sinó el permís que demana de debò cada pantalla."""
    asked = {}

    def everything(_account, code, *_args, **_kwargs):
        asked.setdefault(name, set()).add(code)
        return True

    client = admin_client(make_admin(Role.Code.ADMINISTRATOR))
    client.raise_request_exception = False
    monkeypatch.setattr(permissions, "has_perm", everything)  # el que crida `require_perm`
    for name, kwargs in ROUTES:
        if name.startswith("administration:"):
            client.get(reverse(name, kwargs=kwargs))
    power = {
        name for name, codes in asked.items()
        if any(code.startswith(("core.accounts.", "core.permissions.")) for code in codes)
    }  # fmt: skip
    assert "administration:website_page_editors" in power  # la prova ho sap veure
    assert {name for name in power if can_be_framed(name)} == set()


@pytest.mark.django_db
def test_an_expired_session_is_never_shown_inside_a_frame(client):
    client.cookies[settings.SESSION_COOKIE_NAME] = "caducada"
    response = client.get(reverse("administration:members_list"))
    assert (response.status_code, response[HEADER]) == (401, "DENY")


@pytest.mark.django_db
def test_real_screens_with_a_session(make_admin, personal_account, login_as):  # noqa: F811
    account = make_admin(Role.Code.ADMINISTRATOR)
    client = admin_client(account)
    closed = [
        reverse("administration:accounts"),
        reverse("administration:account_create"),
        reverse("administration:account_roles", args=[account.pk]),
        reverse("administration:reset_credentials", args=[account.pk]),
        reverse("administration:permission_matrix"),
        reverse("administration:login"),
        "/no-existeix/",
    ]
    assert {url: client.get(url)[HEADER] for url in closed} == dict.fromkeys(closed, "DENY")
    side = client.get(reverse("administration:members_list"))
    assert (side.status_code, side[HEADER]) == (200, "SAMEORIGIN")
    # Sense sessió no s'hi veu res: porta a entrar, que mai va dins d'un marc.
    client.logout()
    assert client.get(reverse("administration:members_list")).status_code == 302

    member = login_as(personal_account, AREA_PERSONAL)
    for name in ("core:home", "accounts:security"):
        assert member.get(reverse(name))[HEADER] == "DENY", name


@pytest.mark.django_db
def test_the_tab_bar_knows_which_ones_can_go_to_the_side(make_admin):  # noqa: F811
    client = admin_client(make_admin(Role.Code.ADMINISTRATOR))
    roster, matrix = (reverse(f"administration:{n}") for n in ("members_list", "permission_matrix"))
    answer = client.post(reverse("administration:tab_titles"), {"url": [roster, matrix]}).json()
    assert {tab["url"]: tab["side"] for tab in answer["tabs"]} == {roster: True, matrix: False}
