"""«Continua amb Google» (T-M01-54; decisió 108, D.2), amb un proveïdor fals: cap crida a Google.
El fals fa de Google amb una clau pròpia i el codi real d'authlib valida `state`, `nonce`, PKCE i
el testimoni (signatura, emissor, audiència i caducitat). Només comptes personals; enllaçar un
compte que ja existeix demana la contrasenya; apagat, «no trobat». Només dades inventades."""

import base64
import datetime
import hashlib
import logging
import time
from urllib.parse import parse_qs, urlparse

import pytest
from authlib.integrations.django_client import OAuth
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from joserfc import jwt
from joserfc.jwk import KeySet, RSAKey

from apps.accounts import google
from apps.accounts.models import Account, GoogleIdentity, TotpDevice
from apps.accounts.security import ACCOUNT_MAX_FAILURES, AREA_PERSONAL
from apps.accounts.sessions import AREA_SESSION_KEY, AUTH_AT_SESSION_KEY
from apps.accounts.tests.test_personal_totp import code_for, with_totp
from apps.core import consents
from apps.core.crypto import encrypt
from apps.core.models import AuditEntry, OutgoingEmail, Person, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from conftest import OTHER_PASSWORD, PASSWORD

pytestmark = pytest.mark.django_db
START, RETURN = reverse("accounts:google_start"), reverse("accounts:google_return")
LINK, SIGNUP = reverse("accounts:google_link"), reverse("accounts:google_signup")
CLIENT_ID, ISSUER = "client-de-proves", "https://accounts.google.com"
EMAIL = "nura.blau@example.org"
KEY = RSAKey.generate_key(2048, parameters={"kid": "k1"})
OTHER_KEY = RSAKey.generate_key(2048, parameters={"kid": "k1"})


class FakeGoogle:
    """Fa de Google: el codi real d'authlib, sense xarxa (les metadades i les claus, aquí; el
    testimoni el signa el fals)."""

    def __init__(self):
        self.app = OAuth().register(
            "google",
            client_id=CLIENT_ID,
            client_secret=PASSWORD,
            authorize_url="https://proves.invalid/auth",
            issuer=ISSUER,
            jwks=KeySet([KEY]).as_dict(private=False),
            id_token_signing_alg_values_supported=["RS256"],
            client_kwargs=google.CLIENT_KWARGS,
        )
        self.app.fetch_access_token = self.token
        self.claims, self.key, self.sent, self.nonce = {}, KEY, {}, ""

    def token(self, **params):
        self.sent = params
        now = int(time.time())
        claims = {"iss": ISSUER, "aud": CLIENT_ID, "sub": "g-1", "email": EMAIL,
                  "email_verified": True, "given_name": "Nura", "family_name": "Blau",
                  "iat": now, "exp": now + 600, "nonce": self.nonce, **self.claims}  # fmt: skip
        self.id_token = jwt.encode({"alg": "RS256", "kid": "k1"}, claims, self.key)
        return {
            "access_token": "acces-de-proves",
            "token_type": "Bearer",
            "id_token": self.id_token,
        }


@pytest.fixture
def fake(settings, monkeypatch):
    settings.GOOGLE_OIDC_CLIENT_ID, settings.GOOGLE_OIDC_CLIENT_SECRET = CLIENT_ID, PASSWORD
    Setting.objects.filter(key=google.SWITCH).update(initial_value=True)
    provider = FakeGoogle()
    monkeypatch.setattr(google, "client", lambda: provider.app)
    return provider


@pytest.fixture
def texts(make_admin):  # noqa: F811
    publisher = make_admin("administrator")
    for kind in ("privacy", "newsletter"):
        consents.publish_text(kind, f"Text de prova: {kind}.", by=publisher)


def _account(email=EMAIL, status=Account.Status.ACTIVE, linked=False):
    person = Person.objects.create(first_name="Nura", origin=Person.Origin.WEB)
    account = Account.objects.create_personal(person, email, PASSWORD)
    Account.objects.filter(pk=account.pk).update(status=status)
    if linked:
        GoogleIdentity.objects.create(account=account, subject="g-1")
    return Account.objects.get(pk=account.pk)


def _start(client, fake, next_url=None):
    response = client.post(START, {"next": next_url} if next_url else {})
    query = parse_qs(urlparse(response["Location"]).query)
    fake.nonce = query["nonce"][0]
    return query


def _google(client, fake, next_url=None, state=None):
    query = _start(client, fake, next_url)
    return client.get(RETURN, {"code": "codi-de-proves", "state": state or query["state"][0]})


def _signed_in(client):
    return client.session.get("_auth_user_id")


def _not_found(client):
    assert client.post(START).status_code == 404
    for url in (RETURN, LINK, SIGNUP):
        assert client.get(url).status_code == 404
    assert "Continua amb Google" not in client.get(reverse("accounts:login")).content.decode()


def test_switched_off_or_without_keys_every_route_is_not_found(settings):
    client = Client()
    settings.GOOGLE_OIDC_CLIENT_ID, settings.GOOGLE_OIDC_CLIENT_SECRET = CLIENT_ID, PASSWORD
    _not_found(client)  # amb la clau, però l'ajust apagat (per defecte)
    Setting.objects.filter(key=google.SWITCH).update(initial_value=True)
    settings.GOOGLE_OIDC_CLIENT_SECRET = ""
    _not_found(client)  # l'ajust encès, però sense clau


def test_the_button_is_on_the_personal_login_and_signup_but_never_on_the_admin_login(fake, texts):
    client = Client()
    assert "Continua amb Google" in client.get(reverse("accounts:login")).content.decode()
    assert "Continua amb Google" in client.get(reverse("accounts:signup")).content.decode()
    admin = client.get(reverse("administration:login")).content.decode()
    assert "Continua amb Google" not in admin and START not in admin


def test_start_is_a_post_with_state_nonce_pkce_and_only_name_and_email(fake):
    assert Client().get(START).status_code == 405
    query = _start(Client(), fake)
    assert query["scope"] == ["openid email profile"] and query["client_id"] == [CLIENT_ID]
    assert query["state"][0] and query["nonce"][0] and query["code_challenge_method"] == ["S256"]


def test_a_new_person_creates_the_quick_account_and_goes_back_where_she_wanted(fake, texts):
    client = Client()
    query = _start(client, fake, "/fer-se-soci/")
    response = client.get(RETURN, {"code": "codi-de-proves", "state": query["state"][0]})
    assert response["Location"] == SIGNUP
    verifier = fake.sent["code_verifier"]  # PKCE: el verificador lligat a aquest navegador
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=")
    assert query["code_challenge"] == [challenge.decode()]
    html = client.get(SIGNUP).content.decode()
    assert EMAIL in html and 'value="Nura"' in html
    assert 'name="accept_newsletter" id="id_accept_newsletter">' in html  # sense «checked»
    assert 'name="password"' not in html and 'name="email"' not in html
    versions = ";".join(f"{k}:{t.version}" for k, t in google.signup.current_texts().items())
    data = {"first_name": "Nura", "last_name": "Blau Fons", "accept_privacy": "on",
            "text_versions": versions, "email": "un-altre@example.org"}  # fmt: skip
    response = client.post(SIGNUP, data)
    assert response["Location"] == "/fer-se-soci/"
    account = Account.objects.get(login=EMAIL)  # el correu del navegador no compta
    assert account.status == Account.Status.ACTIVE and not account.has_usable_password()
    assert account.google_identity.subject == "g-1" and _signed_in(client) == str(account.pk)
    assert consents.has_consent(account.person, "privacy")
    assert not consents.has_consent(account.person, "newsletter")
    assert not Account.objects.filter(login="un-altre@example.org").exists()


def test_a_linked_account_enters_and_with_totp_still_needs_the_code(fake):
    account = _account(linked=True)
    client = Client()
    assert _google(client, fake)["Location"] == reverse("core:home")
    assert _signed_in(client) == str(account.pk)
    TotpDevice.objects.create(
        account=account,
        secret_encrypted=encrypt("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"),
        confirmed_at=timezone.now(),
    )
    client = Client()
    assert _google(client, fake)["Location"] == reverse("accounts:login_totp")
    assert not _signed_in(client)


def test_an_existing_account_is_linked_only_with_its_password(fake):
    account = _account()
    client = Client()
    assert _google(client, fake)["Location"] == LINK
    assert EMAIL in client.get(LINK).content.decode()
    response = client.post(LINK, {"password": "no-es-aquesta"})
    assert response.status_code == 200 and not GoogleIdentity.objects.exists()
    assert not _signed_in(client)
    assert client.post(LINK, {"password": PASSWORD})["Location"] == reverse("core:home")
    assert account.google_identity.subject == "g-1" and _signed_in(client) == str(account.pk)
    assert AuditEntry.objects.filter(action=google.LINKED, target_id=str(account.pk)).exists()


def test_nobody_can_reach_the_link_or_signup_steps_without_google(fake):
    _account()
    client = Client()
    assert client.get(LINK)["Location"] == reverse("accounts:login")
    assert client.post(LINK, {"password": PASSWORD})["Location"] == reverse("accounts:login")
    assert client.get(SIGNUP)["Location"] == reverse("accounts:login")
    assert not GoogleIdentity.objects.exists() and not _signed_in(client)


def test_an_unverified_email_is_refused(fake, texts):
    fake.claims = {"email_verified": False}
    client = Client()
    response = _google(client, fake)
    assert response.status_code == 400 and "no ha confirmat" in response.content.decode()
    assert not Account.objects.filter(login=EMAIL).exists() and not _signed_in(client)
    assert client.get(SIGNUP)["Location"] == reverse("accounts:login")


@pytest.mark.parametrize(
    "claims",
    [
        {"nonce": "un-altre"},
        {"aud": "un-altre-client"},
        {"iss": "https://falsa.invalid"},
        {"exp": int(time.time()) - 3600},
        "other-key",
        {"aud": "un-altre-client", "azp": CLIENT_ID},  # revisió 3
    ],  # fmt: skip
    ids=["nonce", "audiencia", "emissor", "caducat", "signatura", "audiencia-amb-azp"],
)
def test_a_bad_id_token_is_refused_and_never_logged(fake, claims, caplog):
    _account(linked=True)
    if claims == "other-key":
        fake.key = OTHER_KEY
    else:
        fake.claims = claims
    client = Client()
    with caplog.at_level(logging.DEBUG):
        response = _google(client, fake)
    assert response.status_code == 400 and not _signed_in(client)
    assert fake.id_token not in caplog.text and "acces-de-proves" not in caplog.text


def test_a_wrong_or_replayed_state_is_refused(fake):
    _account(linked=True)
    client = Client()
    assert _google(client, fake, state="un-altre").status_code == 400
    query = _start(client, fake)
    client.get(RETURN, {"code": "c", "state": query["state"][0]})
    other = Client()  # el `state` d'un altre navegador (entrada forçada) no val
    assert other.get(RETURN, {"code": "c", "state": query["state"][0]}).status_code == 400
    assert not _signed_in(other)


@pytest.mark.parametrize("status", [Account.Status.DISABLED, "locked"])
def test_a_disabled_or_locked_account_does_not_enter(fake, status):
    account = _account(linked=True)
    if status == "locked":
        account.locked_until = timezone.now() + datetime.timedelta(minutes=10)
        account.save()
    else:
        Account.objects.filter(pk=account.pk).update(status=status)
    client = Client()
    assert _google(client, fake).status_code == 403 and not _signed_in(client)


def test_an_admin_account_is_never_found_or_entered(fake, texts, make_admin):  # noqa: F811
    admin = make_admin("administrator", totp=False)
    admin.notification_email = EMAIL
    admin.save()
    GoogleIdentity.objects.create(account=admin, subject="g-1")
    client = Client()
    assert _google(client, fake)["Location"] == SIGNUP  # ni enllaçat ni per correu
    assert not _signed_in(client)


def test_a_malicious_next_goes_home(fake):
    _account(linked=True)
    client = Client()
    assert _google(client, fake, "https://dolent.example/")["Location"] == reverse("core:home")


def test_an_open_session_is_never_replaced(fake, personal_account):
    _account(linked=True)
    client = Client()
    client.force_login(personal_account)
    query = parse_qs(urlparse(Client().post(START)["Location"]).query)
    client.get(RETURN, {"code": "c", "state": query["state"][0]})
    assert _signed_in(client) == str(personal_account.pk)


def test_a_pending_account_never_gets_a_google_account(fake, texts):
    _account(status=Account.Status.PENDING)
    response = _google(Client(), fake)
    assert "Ja vas començar" in response.content.decode() and not GoogleIdentity.objects.exists()


def test_a_known_person_without_account_gets_the_invitation(fake, texts):
    Person.objects.create(first_name="Nura", origin=Person.Origin.IN_PERSON, contact_email=EMAIL)
    response = _google(Client(), fake)
    assert "Revisa el correu" in response.content.decode()
    assert OutgoingEmail.objects.filter(template="invitacio-no-soci", to_address=EMAIL).exists()
    assert not Account.objects.filter(login=EMAIL).exists()


def test_a_consumed_state_cannot_be_used_again(fake):  # revisió 8
    _account(linked=True)
    client = Client()
    fake.claims = {"nonce": "un-altre"}
    query = _start(client, fake)
    back = {"code": "c", "state": query["state"][0]}
    assert client.get(RETURN, back).status_code == 400
    fake.claims = {}
    assert client.get(RETURN, back).status_code == 400 and not _signed_in(client)


def test_a_link_never_replaces_another_google_account(fake):  # revisió 2
    account = _account()
    GoogleIdentity.objects.create(account=account, subject="g-2")
    client = Client()
    assert _google(client, fake)["Location"] == LINK
    response = client.post(LINK, {"password": PASSWORD})
    assert response.status_code == 409 and not _signed_in(client)
    assert GoogleIdentity.objects.get().subject == "g-2"


def test_with_totp_the_link_is_saved_only_after_the_code_and_next_is_kept(fake):  # revisió 4
    account = _account()
    device = with_totp(account)
    client = Client()
    assert _google(client, fake, "/fer-se-soci/")["Location"] == LINK
    assert client.post(LINK, {"password": PASSWORD})["Location"] == reverse("accounts:login_totp")
    assert not GoogleIdentity.objects.exists()  # encara no
    response = client.post(reverse("accounts:login_totp"), {"code": code_for(device)})
    assert response["Location"] == "/fer-se-soci/"
    assert GoogleIdentity.objects.get().account == account
    assert OutgoingEmail.objects.filter(template=google.NOTICE_TEMPLATE).count() == 1


def test_wrong_passwords_on_the_link_step_count_for_the_lock(fake):  # revisió 8
    account = _account()
    client = Client()
    _google(client, fake)
    for _attempt in range(ACCOUNT_MAX_FAILURES):
        client.post(LINK, {"password": OTHER_PASSWORD})
    account.refresh_from_db()
    assert account.is_locked(timezone.now())
    assert client.post(LINK, {"password": PASSWORD}).status_code == 200  # bloquejat: no entra
    assert not GoogleIdentity.objects.exists() and not _signed_in(client)


def test_the_link_is_visible_and_can_be_undone(fake, login_as):  # revisió 2
    account = _account(linked=True)
    client = login_as(account, AREA_PERSONAL)
    assert "Google enllaçat" in client.get(reverse("accounts:security")).content.decode()
    response = client.post(reverse("accounts:google_unlink"))
    assert response["Location"] == reverse("accounts:security")
    assert not GoogleIdentity.objects.exists()
    assert AuditEntry.objects.filter(action=google.UNLINKED).exists()


def test_unlinking_ends_the_other_sessions_and_keeps_this_one(fake):  # revisió de la 55, 1
    account = _account(linked=True)
    sessions = []
    for _ in range(2):
        client = Client()
        client.force_login(account)
        session = client.session
        session.update({AREA_SESSION_KEY: AREA_PERSONAL, AUTH_AT_SESSION_KEY: time.time()})
        session.save()
        sessions.append(client)
    other, owner = sessions
    owner.post(reverse("accounts:google_unlink"))
    assert owner.get(reverse("accounts:security")).status_code == 200
    assert other.get(reverse("accounts:security")).status_code == 401  # sessió caducada


def test_leaving_the_flow_leaves_nothing_in_the_session(fake):  # revisió 7
    _account()
    client = Client()
    _google(client, fake)
    assert google.SESSION_KEY in client.session
    client.get(reverse("accounts:login"))
    assert google.SESSION_KEY not in client.session
