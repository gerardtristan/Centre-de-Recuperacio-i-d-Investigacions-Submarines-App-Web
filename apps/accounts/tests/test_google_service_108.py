"""Servei de «Continua amb Google» (T-M01-54a; decisió 108, D.2): l'interruptor i les claus, la
identitat només amb el correu verificat, el compte nou i l'enllaç, i l'esborrat (RGPD). Les
pantalles i el protocol, amb el proveïdor fals, són a `test_google_108.py`. Dades inventades."""

import time

import pytest
from django.contrib.sessions.backends.db import SessionStore
from django.urls import reverse

from apps.accounts import email_links, google, reauth, tokens
from apps.accounts import privacy as accounts_privacy
from apps.accounts.models import Account, FailedLogin, GoogleIdentity
from apps.accounts.security import AREA_PERSONAL
from apps.core import consents, crypto, roles
from apps.core.models import AuditEntry, OutgoingEmail, Person, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from conftest import NEW_PASSWORD, PASSWORD, CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db
EMAIL = "nura.blau@example.org"
CLAIMS = {"sub": "g-1", "email": "Nura.Blau@Example.org", "email_verified": True,
          "given_name": "Nura", "family_name": "Blau", "picture": "x.jpg"}  # fmt: skip


@pytest.fixture
def texts(make_admin):  # noqa: F811
    publisher = make_admin("administrator")
    for kind in ("privacy", "newsletter"):
        consents.publish_text(kind, f"Text de prova: {kind}.", by=publisher)
    return google.signup.current_texts()


def test_it_is_off_by_default_and_needs_both_keys(settings):
    assert Setting.objects.get(key=google.SWITCH).initial_value is False
    settings.GOOGLE_OIDC_CLIENT_ID, settings.GOOGLE_OIDC_CLIENT_SECRET = "id", PASSWORD
    assert not google.enabled()
    Setting.objects.filter(key=google.SWITCH).update(initial_value=True)
    assert google.enabled()
    settings.GOOGLE_OIDC_CLIENT_SECRET = ""
    assert not google.enabled()


def test_the_identity_keeps_only_name_and_verified_email():
    identity = google.identity_from({"userinfo": CLAIMS})
    assert identity["email"] == EMAIL and identity["sub"] == "g-1"
    assert set(identity) == {"sub", "email", "first_name", "last_name", "at"}  # ni la foto
    for bad in ({"email_verified": False}, {"email_verified": "true"}, {"email_verified": "false"},
                {"sub": ""}, {"email": ""}):  # fmt: skip
        assert google.identity_from({"userinfo": {**CLAIMS, **bad}}) is None
    assert google.identity_from({"access_token": "x"}) is None  # sense testimoni validat


def test_a_new_account_is_active_without_password_and_linked(texts, rf):
    request = rf.post("/")
    request.session = {}
    identity = google.identity_from({"userinfo": CLAIMS})
    data = {"first_name": "Nura", "last_name": "Blau Fons", "accept_newsletter": False}
    account = google.create_account(request, identity, data, texts)
    assert account.kind == Account.Kind.PERSONAL and account.status == Account.Status.ACTIVE
    assert not account.has_usable_password() and account.google_identity.subject == "g-1"
    assert consents.has_consent(account.person, "privacy")
    assert not consents.has_consent(account.person, "newsletter")
    entry = AuditEntry.objects.get(action=google.CREATED)
    assert "g-1" not in str(entry.details) and EMAIL not in str(entry.details)
    assert google.create_account(request, identity, data, texts) is None  # ja té compte


def test_a_known_person_gets_the_invitation_and_no_new_person(texts, rf):
    request = rf.post("/")
    request.session = {}
    Person.objects.create(first_name="Nura", origin=Person.Origin.IN_PERSON, contact_email=EMAIL)
    identity = google.identity_from({"userinfo": CLAIMS})
    assert (
        google.create_account(request, identity, {"first_name": "N", "last_name": ""}, texts)
        is None
    )
    assert Person.objects.count() == 2  # l'administradora dels textos i la Nura
    assert OutgoingEmail.objects.filter(template="invitacio-no-soci", to_address=EMAIL).exists()


def test_only_personal_accounts_are_found(make_admin):  # noqa: F811
    admin = make_admin("administrator")
    GoogleIdentity.objects.create(account=admin, subject="g-1")
    assert google.linked_account("g-1") is None
    assert google.personal_account(admin.login) is None


def test_erasure_removes_the_google_link_and_export_gives_the_identifier(rf):
    person = Person.objects.create(first_name="Nura", origin=Person.Origin.WEB)
    account = Account.objects.create_personal(person, EMAIL, PASSWORD)
    google.link(account, "g-1", request=None)
    assert accounts_privacy.export(person)[0]["google_identificador"] == "g-1"  # revisió 7
    person.anonymous_ref, person.status = "A-0001", Person.Status.ANONYMISED
    person.save()
    accounts_privacy.anonymise(person, by=None)
    assert not GoogleIdentity.objects.exists()


def _personal(email=EMAIL, password=PASSWORD):
    person = Person.objects.create(first_name="Nura", origin=Person.Origin.WEB)
    account = Account.objects.create_personal(person, email, password)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    return Account.objects.get(pk=account.pk)


def _notices():
    return OutgoingEmail.objects.filter(template=google.NOTICE_TEMPLATE)


def test_linking_tells_the_holder_and_never_replaces_or_takes_a_link():  # revisió 2
    account, other = _personal(), _personal("altra@example.org")
    assert google.link(account, "g-1", request=None)
    assert _notices().get().to_address == EMAIL
    assert not google.link(account, "g-2", request=None)  # un altre compte de Google: no
    assert account.google_identity.subject == "g-1"
    assert not google.link(other, "g-1", request=None)  # el de Google d'un altre compte: no
    assert _notices().count() == 1


def test_a_new_account_with_google_tells_the_holder(texts, rf):
    request = rf.post("/")
    request.session = {}
    identity = google.identity_from({"userinfo": CLAIMS})
    google.create_account(request, identity, {"first_name": "N", "last_name": ""}, texts)
    assert _notices().get().to_address == EMAIL


def test_a_password_reset_or_a_new_login_email_unlinks_google(rf):  # revisió 2
    account = _personal()
    google.link(account, "g-1", request=None)
    token = tokens.make_token(account, tokens.RESET_PASSWORD)
    data = {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD}
    assert email_links.reset_password(token, data).done
    assert not GoogleIdentity.objects.exists()
    account.refresh_from_db()
    google.link(account, "g-1", request=None)
    token = crypto.encrypt("nou@example.org")
    assert email_links.confirm_email_change(
        tokens.make_token(account, tokens.CHANGE_EMAIL, e=token)
    )
    assert not GoogleIdentity.objects.exists()
    unlinked = AuditEntry.objects.filter(action=google.UNLINKED)
    assert sorted(e.details["reason"] for e in unlinked) == ["email_changed", "password_reset"]


def test_a_pending_link_waits_for_the_code_and_expires(rf):  # revisió 4
    account, other = _personal(), _personal("altra@example.org")
    request = rf.post("/")
    request.session = SessionStore()
    google.remember_pending_link(request, account, "g-1")
    google.finish_pending_link(request, other)  # un altre compte: res
    assert not GoogleIdentity.objects.exists()
    google.remember_pending_link(request, account, "g-1")
    request.session[google.PENDING_LINK_KEY]["at"] = time.time() - google.IDENTITY_SECONDS - 1
    google.finish_pending_link(request, account)  # caducat: res
    assert not GoogleIdentity.objects.exists()
    google.remember_pending_link(request, account, "g-1")
    google.finish_pending_link(request, account)
    assert account.google_identity.subject == "g-1"


def test_the_identity_expires_after_ten_minutes(rf):  # revisió 8
    request = rf.get("/")
    request.session = SessionStore()
    google.remember(request, {**google.identity_from({"userinfo": CLAIMS})})
    assert google.remembered(request)
    request.session[google.SESSION_KEY]["at"] -= google.IDENTITY_SECONDS + 1
    assert google.remembered(request) is None and google.SESSION_KEY not in request.session


def test_an_account_without_password_is_told_to_choose_one_not_that_it_is_wrong(rf):  # revisió 5
    account = _personal(password=None)
    request = rf.post("/")
    request.session, request.user = SessionStore(), account
    error = reauth.require_recent_auth(request, 0, password=PASSWORD)
    assert "Tria una contrasenya" in error and reverse("accounts:password_reset_request") in error
    assert not FailedLogin.objects.exists()


def test_erasing_the_account_from_the_app_without_password(login_as):  # revisió 5
    account = _personal(password=None)
    client = login_as(account, AREA_PERSONAL)
    response = client.post(reverse("members:erase"), {"confirm": "on", "password": "x"})
    html = response.content.decode()
    assert "Tria una contrasenya" in html and "Contrasenya incorrecta" not in html
    assert not AuditEntry.objects.filter(action="persons.erasure_requested").exists()


class TestTwoSignupsAtOnce(CommittedDataTestCase):  # revisió 6
    def test_only_one_account_and_no_error(self):
        publisher = Account.objects.create_admin(
            Person.objects.create(first_name="Admin", origin="in_person"), "publica.prova"
        )
        roles.grant_initial_administrator(publisher)
        consents.publish_text("privacy", "Text de prova: privacy.", by=publisher)
        texts = google.signup.current_texts()
        identity = google.identity_from({"userinfo": CLAIMS})

        def create():
            from django.test import RequestFactory

            request = RequestFactory().post("/")
            request.session = {}
            data = {"first_name": "Nura", "last_name": ""}
            return google.create_account(request, identity, data, texts) is not None

        assert sorted(run_together([create, create])) == [False, True]
        assert Account.objects.filter(login=EMAIL).count() == 1
