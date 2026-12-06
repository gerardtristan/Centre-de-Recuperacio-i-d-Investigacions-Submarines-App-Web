"""Pantalles de les claus d'accés (T-M01-55b; decisió 108, D.3) amb l'autenticador fals: entrar
des de l'entrada personal (mai l'administració), doble factor, compte desactivat o bloquejat,
`next` maliciós, sessió oberta; gestionar només les claus pròpies; apagat, «no trobat». Dades
inventades."""

import datetime
import json
import time

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts import passkeys
from apps.accounts.models import Account, FailedLogin, Passkey, TotpDevice
from apps.accounts.security import AREA_PERSONAL, IP_MAX_FAILURES
from apps.accounts.sessions import AREA_SESSION_KEY, AUTH_AT_SESSION_KEY
from apps.core.crypto import encrypt
from apps.core.models import AuditEntry, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from conftest import OTHER_PASSWORD, PASSWORD

from .test_passkeys_service_108 import FakeAuthenticator, account  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
OPTIONS, LOGIN = reverse("accounts:passkey_login_options"), reverse("accounts:passkey_login")
LIST = reverse("accounts:passkeys")
REGISTER_OPTIONS = reverse("accounts:passkey_register_options")
REGISTER = reverse("accounts:passkey_register")


@pytest.fixture
def on(db):
    Setting.objects.filter(key=passkeys.SWITCH).update(initial_value=True)


def _signed_in(client):
    return client.session.get("_auth_user_id")


def _add(client, device, name="Mòbil", **extra):
    response = client.post(REGISTER_OPTIONS, {"name": name, **extra})
    if response.status_code != 200:
        return response
    body = {"credential": json.loads(device.create(response.content.decode())), "name": name}
    return client.post(REGISTER, json.dumps(body), content_type="application/json")


def _enter(client, device, next_url=None):
    options = client.post(OPTIONS).content.decode()
    body = {"credential": json.loads(device.get(options)), "next": next_url}
    return client.post(LOGIN, json.dumps(body), content_type="application/json")


def _personal_session(who, area=AREA_PERSONAL):
    client = Client()
    client.force_login(who)
    session = client.session
    session.update({AREA_SESSION_KEY: area, AUTH_AT_SESSION_KEY: time.time()})
    session.save()
    return client


@pytest.fixture
def device(on, account, login_as):  # noqa: F811
    device = FakeAuthenticator()
    assert _add(login_as(account, AREA_PERSONAL), device).json()["redirect"] == LIST
    return device


def test_switched_off_every_route_is_not_found(account, login_as):  # noqa: F811
    client = Client()
    assert client.post(OPTIONS).status_code == 404 and client.post(LOGIN).status_code == 404
    assert "data-clau-entrada" not in client.get(reverse("accounts:login")).content.decode()
    client = login_as(account, AREA_PERSONAL)
    assert client.get(LIST).status_code == 404 and client.post(REGISTER_OPTIONS).status_code == 404
    assert "Claus d" not in client.get(reverse("accounts:security")).content.decode()


def test_the_button_is_on_the_personal_login_and_never_on_the_admin_login(on):
    assert "data-clau-entrada" in Client().get(reverse("accounts:login")).content.decode()
    assert "data-clau-entrada" not in Client().get(reverse("administration:login")).content.decode()
    assert Client().get(OPTIONS).status_code == 405


def test_a_member_adds_a_passkey_and_enters_with_it(device, account):  # noqa: F811
    assert Passkey.objects.get().account == account
    client = Client()
    assert _enter(client, device).json() == {"redirect": reverse("core:home")}
    assert _signed_in(client) == str(account.pk)


def test_with_totp_the_passkey_counts_as_second_factor(device, account):  # noqa: F811
    # P-792 B (decisió 109): la clau amb verificació de la persona ja és el doble factor.
    TotpDevice.objects.create(
        account=account,
        secret_encrypted=encrypt("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"),
        confirmed_at=timezone.now(),
    )
    client = Client()
    assert _enter(client, device, "/compte/seguretat/").json() == {"redirect": "/compte/seguretat/"}
    assert _signed_in(client) == str(account.pk)
    # Revisió del lot: quina clau i que la verificació de la persona ha substituït el codi.
    entry = AuditEntry.objects.get(action=passkeys.USED)
    assert entry.details == {
        "passkey": Passkey.objects.get().pk,
        "user_verified": True,
        "totp_skipped": True,
    }


def test_with_totp_a_passkey_without_user_verification_does_not_enter(device, account):  # noqa: F811
    TotpDevice.objects.create(
        account=account,
        secret_encrypted=encrypt("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"),
        confirmed_at=timezone.now(),
    )
    device.verified = False
    client = Client()
    assert _enter(client, device).status_code == 400 and not _signed_in(client)


def test_with_totp_the_password_login_still_asks_the_code(on, account):  # noqa: F811
    TotpDevice.objects.create(
        account=account,
        secret_encrypted=encrypt("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"),
        confirmed_at=timezone.now(),
    )
    client = Client()
    response = client.post(
        reverse("accounts:login"), {"login": account.login, "password": PASSWORD}
    )
    assert response.url.startswith(reverse("accounts:login_totp")) and not _signed_in(client)


@pytest.mark.parametrize("state", ["disabled", "locked"])
def test_a_disabled_or_locked_account_does_not_enter(device, account, state):  # noqa: F811
    if state == "locked":
        account.locked_until = timezone.now() + datetime.timedelta(minutes=10)
    else:
        account.status = Account.Status.DISABLED
    account.save()
    client = Client()
    response = _enter(client, device)
    assert response.status_code == 400 and not _signed_in(client)


def test_an_unknown_passkey_or_garbage_does_not_enter(on):
    client = Client()
    assert _enter(client, FakeAuthenticator()).status_code == 400
    client.post(OPTIONS)
    assert client.post(LOGIN, "no és json", content_type="application/json").status_code == 400
    assert not _signed_in(client)


def test_a_malicious_next_goes_home(device):
    assert _enter(Client(), device, "https://dolent.example/").json()["redirect"] == "/"


def test_an_open_session_is_never_replaced(device, personal_account, login_as):
    client = login_as(personal_account, AREA_PERSONAL)
    _enter(client, device)
    assert _signed_in(client) == str(personal_account.pk)


def test_adding_a_passkey_needs_a_recent_entry_or_the_password(on, account, login_as):  # noqa: F811
    client = login_as(account, AREA_PERSONAL)
    session = client.session
    session[AUTH_AT_SESSION_KEY] = time.time() - 3600
    session.save()
    assert _add(client, FakeAuthenticator()).status_code == 403
    assert _add(client, FakeAuthenticator(), password=OTHER_PASSWORD).status_code == 403
    assert _add(client, FakeAuthenticator(), password=PASSWORD).json()["redirect"] == LIST
    assert Passkey.objects.count() == 1


def test_only_the_own_passkeys_are_seen_renamed_or_removed(device, personal_account, login_as):
    passkey = Passkey.objects.get()
    other = login_as(personal_account, AREA_PERSONAL)
    assert "Mòbil" not in other.get(LIST).content.decode()
    rename = reverse("accounts:passkey_rename", args=[passkey.pk])
    remove = reverse("accounts:passkey_remove", args=[passkey.pk])
    assert other.post(rename, {"name": "Meu"}).status_code == 404
    assert other.post(remove).status_code == 404
    owner = login_as(passkey.account, AREA_PERSONAL)
    assert "Mòbil" in owner.get(LIST).content.decode()
    owner.post(rename, {"name": "Portàtil"})
    assert Passkey.objects.get().name == "Portàtil"
    owner.post(remove)
    assert not Passkey.objects.exists()


def test_an_admin_session_cannot_manage_passkeys(on, make_admin, login_as):  # noqa: F811
    from apps.accounts.security import AREA_ADMIN

    client = login_as(make_admin("administrator"), AREA_ADMIN)
    assert client.get(LIST).status_code in (302, 403, 404)
    assert client.post(REGISTER_OPTIONS, {"name": "x"}).status_code in (302, 403, 404)
    assert not Passkey.objects.exists()


def test_an_account_without_password_is_told_to_enter_again_not_shown_html(on, account, login_as):  # noqa: F811
    account.set_unusable_password()  # creat amb Google (T-M01-54)
    account.save()
    client = login_as(account, AREA_PERSONAL)
    session = client.session
    session[AUTH_AT_SESSION_KEY] = time.time() - 3600
    session.save()
    html = client.get(LIST).content.decode()
    assert "torna a entrar" in html and reverse("accounts:password_reset_request") in html
    error = _add(client, FakeAuthenticator(), password=PASSWORD).json()["error"]
    assert "Tria una contrasenya" in error and "<a" not in error  # el JS el mostra com a text


def test_removing_a_passkey_ends_the_other_sessions_and_keeps_this_one(device, account):  # noqa: F811
    """Revisió 1: qui ha entrat amb la clau treta en perd la sessió."""
    other, owner = _personal_session(account), _personal_session(account)
    assert other.get(LIST).status_code == 200
    owner.post(reverse("accounts:passkey_remove", args=[Passkey.objects.get().pk]))
    assert owner.get(LIST).status_code == 200
    assert other.get(LIST).status_code == 401  # sessió caducada


def test_a_next_that_is_not_text_goes_home(device):  # revisió 2
    for bad in ({"x": 1}, ["/"], 7):
        assert _enter(Client(), device, bad).json()["redirect"] == "/"


def test_the_login_challenge_has_the_login_attempt_limit(device):  # revisió 7
    client = Client()
    assert _enter(client, FakeAuthenticator()).status_code == 400
    assert FailedLogin.objects.filter(area=AREA_PERSONAL).count() == 1
    FailedLogin.objects.bulk_create(
        FailedLogin(ip_address="127.0.0.1", area=AREA_PERSONAL) for _ in range(IP_MAX_FAILURES)
    )
    assert client.post(OPTIONS).status_code == 429
    response = client.post(LOGIN, "{}", content_type="application/json")
    assert response.status_code == 429 and not Passkey.objects.get().last_used_at


def test_with_an_admin_session_open_it_behaves_like_the_password_login(device, account, make_admin):  # noqa: F811
    from apps.accounts.security import AREA_ADMIN

    for how in ("password", "passkey"):
        client = _personal_session(make_admin("administrator"), AREA_ADMIN)
        if how == "password":
            client.post(reverse("accounts:login"), {"login": account.login, "password": PASSWORD})
            expected = _signed_in(client)
        else:
            _enter(client, device)
            assert _signed_in(client) == expected


def test_the_session_key_changes_on_entry(device, account):  # noqa: F811
    client = Client()
    client.post(OPTIONS)
    before = client.session.session_key
    _enter(client, device)
    assert _signed_in(client) == str(account.pk) and client.session.session_key != before


def test_csrf_is_enforced(device):
    client = Client(enforce_csrf_checks=True)
    assert client.post(OPTIONS).status_code == 403
    assert client.post(LOGIN, "{}", content_type="application/json").status_code == 403


def test_a_pending_account_does_not_enter(device, account):  # noqa: F811
    Account.objects.filter(pk=account.pk).update(status=Account.Status.PENDING)
    client = Client()
    assert _enter(client, device).status_code == 400 and not _signed_in(client)


def test_switched_off_register_rename_and_remove_are_not_found(device, account, login_as):  # noqa: F811
    passkey = Passkey.objects.get()
    Setting.objects.filter(key=passkeys.SWITCH).update(initial_value=False)
    client = login_as(account, AREA_PERSONAL)
    assert client.post(REGISTER, "{}", content_type="application/json").status_code == 404
    for name in ("passkey_rename", "passkey_remove"):
        assert client.post(reverse(f"accounts:{name}", args=[passkey.pk])).status_code == 404
    assert Passkey.objects.filter(name=passkey.name).exists()


def test_a_duplicate_passkey_gives_an_error_not_a_500(device, account, login_as, monkeypatch):  # noqa: F811
    from django.db.models import QuerySet

    client = login_as(account, AREA_PERSONAL)
    response = client.post(REGISTER_OPTIONS, {"name": "Còpia"})
    monkeypatch.setattr(QuerySet, "exists", lambda self: False)
    body = {"credential": json.loads(device.create(response.content.decode())), "name": "Còpia"}
    assert (
        client.post(REGISTER, json.dumps(body), content_type="application/json").status_code == 400
    )


def test_without_totp_the_record_says_no_code_was_skipped(device, account):  # noqa: F811
    _enter(Client(), device)
    assert AuditEntry.objects.get(action=passkeys.USED).details["totp_skipped"] is False


def test_enrolling_totp_warns_about_passkeys_that_enter_without_the_code(device, account, login_as):  # noqa: E501, F811
    # P-826: les claus que ja hi són entren sense el codi; l'avís ho diu i porta on treure-les.
    html = login_as(account, AREA_PERSONAL).get(reverse("accounts:totp_enrol")).content.decode()
    assert "Tens 1 clau d'accés: hi entra sense el codi" in html
    assert f'<a href="{reverse("accounts:security")}">Seguretat del compte</a>' in html


def test_enrolling_totp_without_passkeys_has_no_warning(on, account, login_as):  # noqa: F811
    html = login_as(account, AREA_PERSONAL).get(reverse("accounts:totp_enrol")).content.decode()
    assert "Tens 1 clau" not in html and "sense el codi perquè" not in html
