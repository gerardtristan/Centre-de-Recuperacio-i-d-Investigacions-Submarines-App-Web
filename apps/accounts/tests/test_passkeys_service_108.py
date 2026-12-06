"""Servei de les claus d'accés (T-M01-55a; decisió 108, D.3) amb un autenticador fals (una clau
P-256 en memòria que respon com un mòbil): el codi real de `webauthn` valida el repte, l'origen,
el domini, la verificació de l'usuari, la signatura i el comptador. Només comptes personals; cap
dada biomètrica; apagat per defecte. Dades inventades."""

import base64
import dataclasses
import hashlib
import json
import os

import cbor2
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from django.contrib.sessions.backends.db import SessionStore
from django.db.models import QuerySet
from django.utils import timezone

from apps.accounts import email_links, passkeys, tokens
from apps.accounts import privacy as accounts_privacy
from apps.accounts.models import Account, Passkey
from apps.core.models import AuditEntry, OutgoingEmail, Person, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from conftest import NEW_PASSWORD, PASSWORD

pytestmark = pytest.mark.django_db


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


class FakeAuthenticator:
    """Fa de mòbil amb una clau d'accés: crea la credencial i signa els reptes."""

    def __init__(self, rp_id="testserver", origin="http://testserver"):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.credential_id, self.count = os.urandom(16), 0
        self.rp_id, self.origin, self.verified = rp_id, origin, True

    def _auth_data(self, attested=False):
        flags = 0x01 | (0x04 if self.verified else 0) | (0x40 if attested else 0)
        data = hashlib.sha256(self.rp_id.encode()).digest() + bytes([flags])
        data += self.count.to_bytes(4, "big")
        if attested:
            numbers = self.key.public_key().public_numbers()
            cose = {1: 2, 3: -7, -1: 1, -2: numbers.x.to_bytes(32, "big"),
                    -3: numbers.y.to_bytes(32, "big")}  # fmt: skip
            data += bytes(16) + len(self.credential_id).to_bytes(2, "big") + self.credential_id
            data += cbor2.dumps(cose)
        return data

    def _client_data(self, kind, options):
        challenge = json.loads(options)["challenge"]
        return json.dumps({"type": kind, "challenge": challenge, "origin": self.origin}).encode()

    def _credential(self, response):
        cid = b64(self.credential_id)
        return json.dumps({"id": cid, "rawId": cid, "type": "public-key", "response": response})

    def create(self, options: str) -> str:
        client_data = self._client_data("webauthn.create", options)
        attestation = {"fmt": "none", "attStmt": {}, "authData": self._auth_data(attested=True)}
        response = {"clientDataJSON": b64(client_data),
                    "attestationObject": b64(cbor2.dumps(attestation))}  # fmt: skip
        return self._credential(response)

    def get(self, options: str) -> str:
        self.count += 1
        client_data, data = self._client_data("webauthn.get", options), self._auth_data()
        signature = self.key.sign(
            data + hashlib.sha256(client_data).digest(), ec.ECDSA(hashes.SHA256())
        )
        response = {"clientDataJSON": b64(client_data), "authenticatorData": b64(data),
                    "signature": b64(signature)}  # fmt: skip
        return self._credential(response)


@pytest.fixture
def request_(rf):
    request = rf.post("/")
    request.session = SessionStore()
    return request


@pytest.fixture
def account(db):
    person = Person.objects.create(first_name="Nura", origin=Person.Origin.WEB)
    account = Account.objects.create_personal(person, "nura.blau@example.org", PASSWORD)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    return Account.objects.get(pk=account.pk)


def _register(request, account, device):
    return passkeys.register(
        request, account, device.create(passkeys.registration_options(request, account)), "Mòbil"
    )


def test_it_is_off_by_default():
    assert Setting.objects.get(key=passkeys.SWITCH).initial_value is False
    assert not passkeys.enabled()


def test_a_passkey_is_registered_and_signs_in_storing_no_biometric_data(request_, account):
    device = FakeAuthenticator()
    options = json.loads(passkeys.registration_options(request_, account))
    assert options["authenticatorSelection"]["userVerification"] == "required"
    assert options["authenticatorSelection"]["residentKey"] == "required"
    passkey = passkeys.register(request_, account, device.create(json.dumps(options)), "Mòbil")
    assert bytes(passkey.credential_id) == device.credential_id and passkey.sign_count == 0
    fields = {f.name for f in Passkey._meta.get_fields()}
    assert fields == {"id", "account", "name", "credential_id", "public_key", "sign_count",
                      "created_at", "last_used_at"}  # fmt: skip
    passkey_used = passkeys.authenticate(request_, device.get(passkeys.login_options(request_)))
    assert passkey_used.account == account
    passkey.refresh_from_db()
    assert passkey.sign_count == 1 and passkey.last_used_at is not None
    details = " ".join(str(e.details) for e in AuditEntry.objects.filter(action=passkeys.ADDED))
    assert b64(device.credential_id) not in details and "public" not in details


def test_the_registration_options_exclude_the_passkeys_already_added(request_, account):
    device = FakeAuthenticator()
    _register(request_, account, device)
    options = json.loads(passkeys.registration_options(request_, account))
    assert [c["id"] for c in options["excludeCredentials"]] == [b64(device.credential_id)]
    assert _register(request_, account, device) is None  # la mateixa credencial, dues vegades no


def test_a_challenge_is_used_once(request_, account):
    device = FakeAuthenticator()
    _register(request_, account, device)
    response = device.get(passkeys.login_options(request_))
    assert passkeys.authenticate(request_, response).account == account
    assert passkeys.authenticate(request_, response) is None  # repetir la resposta
    response = device.get(passkeys.login_options(request_))
    request_.session[passkeys.LOGIN_KEY]["at"] -= passkeys.CHALLENGE_SECONDS + 1  # caducat
    assert passkeys.authenticate(request_, response) is None


def test_without_user_verification_nothing_is_registered_or_entered(request_, account):
    device = FakeAuthenticator()
    device.verified = False
    assert _register(request_, account, device) is None
    device.verified = True
    _register(request_, account, device)
    device.verified = False
    assert passkeys.authenticate(request_, device.get(passkeys.login_options(request_))) is None


def test_a_counter_that_does_not_grow_is_refused(request_, account):
    device = FakeAuthenticator()
    _register(request_, account, device)
    passkeys.authenticate(request_, device.get(passkeys.login_options(request_)))
    passkeys.authenticate(request_, device.get(passkeys.login_options(request_)))
    device.count = 0  # una còpia de la clau
    assert passkeys.authenticate(request_, device.get(passkeys.login_options(request_))) is None
    entry = AuditEntry.objects.get(action=passkeys.REFUSED)  # revisió 3: queda rastre
    assert entry.details == {"passkey": Passkey.objects.get().pk, "reason": "sign_count"}


@pytest.mark.parametrize("where", ["origin", "rp_id"])
def test_another_site_cannot_use_the_passkey(request_, account, where):
    device = FakeAuthenticator()
    _register(request_, account, device)
    setattr(device, where, "https://falsa.invalid" if where == "origin" else "falsa.invalid")
    assert passkeys.authenticate(request_, device.get(passkeys.login_options(request_))) is None


def test_the_challenge_of_another_account_does_not_register(request_, account, make_person):
    other = Account.objects.create_personal(make_person(), "altra@example.org", PASSWORD)
    options = passkeys.registration_options(request_, other)
    assert passkeys.register(request_, account, FakeAuthenticator().create(options), "x") is None


def test_an_admin_passkey_is_never_found(request_, make_admin):  # noqa: F811
    admin, device = make_admin("administrator"), FakeAuthenticator()
    assert _register(request_, admin, device)  # el servei no el crea per a ningú: ho fan les vistes
    assert passkeys.authenticate(request_, device.get(passkeys.login_options(request_))) is None


def test_garbage_is_refused(request_, account):
    passkeys.login_options(request_)
    assert passkeys.authenticate(request_, "no és json") is None
    assert passkeys.authenticate(request_, '{"rawId": "AAAA"}') is None


def test_rename_and_remove_leave_a_record(request_, account):
    passkey = _register(request_, account, FakeAuthenticator())
    passkeys.rename(passkey, "Portàtil", request=request_)
    passkeys.remove(passkey, request=request_)
    assert not Passkey.objects.exists()
    actions = set(AuditEntry.objects.values_list("action", flat=True))
    assert {passkeys.ADDED, passkeys.RENAMED, passkeys.REMOVED} <= actions


def test_erasure_removes_the_passkeys_and_export_gives_name_and_dates(request_, account):
    _register(request_, account, FakeAuthenticator())
    person = account.person
    [exported] = accounts_privacy.export(person)[0]["claus_d_acces"]  # revisió 6
    assert set(exported) == {"nom", "afegida", "ultima_entrada"} and exported["nom"] == "Mòbil"
    person.anonymous_ref, person.status = "A-0001", Person.Status.ANONYMISED
    person.save()
    accounts_privacy.anonymise(person, by=None)
    assert not Passkey.objects.exists()


def test_adding_a_passkey_tells_the_holder(request_, account):
    _register(request_, account, FakeAuthenticator())
    notice = OutgoingEmail.objects.get(template=passkeys.NOTICE_TEMPLATE)
    assert notice.to_address == account.login and "Mòbil" in notice.body_text
    assert timezone.localtime().strftime("%d/%m/%Y") in notice.body_text  # revisió 7


def test_a_password_reset_by_email_removes_every_passkey(request_, account):
    _register(request_, account, FakeAuthenticator())
    token = tokens.make_token(account, tokens.RESET_PASSWORD)
    data = {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD}
    assert email_links.reset_password(token, data).done
    assert not Passkey.objects.exists()


def test_a_duplicate_at_the_same_time_is_refused_not_an_error(request_, account, monkeypatch):
    """Revisió 4: dues altes de la mateixa clau alhora passen totes dues la comprovació prèvia;
    la segona topa amb la restricció única i torna None, mai un 500."""
    device = FakeAuthenticator()
    assert _register(request_, account, device)
    monkeypatch.setattr(QuerySet, "exists", lambda self: False)
    assert _register(request_, account, device) is None
    assert Passkey.objects.count() == 1


def test_the_number_of_passkeys_per_account_is_a_setting(request_, account):  # revisió 4
    assert Setting.objects.get(key=passkeys.MAX_SETTING).initial_value == 10
    Setting.objects.filter(key=passkeys.MAX_SETTING).update(initial_value=1)
    assert _register(request_, account, FakeAuthenticator())
    assert _register(request_, account, FakeAuthenticator()) is None
    assert Passkey.objects.count() == 1


def test_the_site_comes_from_the_environment_when_set(request_, account, settings):  # revisió 5
    settings.WEBAUTHN_RP_ID, settings.WEBAUTHN_ORIGINS = "cris.example", ["https://cris.example"]
    assert _register(request_, account, FakeAuthenticator()) is None  # el del servidor de proves
    assert _register(request_, account, FakeAuthenticator("cris.example", "https://cris.example"))


def test_a_response_without_user_verification_never_returns_the_key(request_, account, monkeypatch):  # noqa: E501
    # Revisió del lot (defensa en profunditat): encara que la llibreria deixés passar una resposta
    # sense la verificació de la persona, `authenticate` no torna cap clau.
    device = FakeAuthenticator()
    _register(request_, account, device)
    real = passkeys.verify_authentication_response
    monkeypatch.setattr(
        passkeys,
        "verify_authentication_response",
        lambda **kw: dataclasses.replace(real(**kw), user_verified=False),
    )
    assert passkeys.authenticate(request_, device.get(passkeys.login_options(request_))) is None
