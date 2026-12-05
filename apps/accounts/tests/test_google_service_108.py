"""Servei de «Continua amb Google» (T-M01-54a; decisió 108, D.2): l'interruptor i les claus, la
identitat només amb el correu verificat, el compte nou i l'enllaç, i l'esborrat (RGPD). Les
pantalles i el protocol, amb el proveïdor fals, són a `test_google_108.py`. Dades inventades."""

import pytest

from apps.accounts import google
from apps.accounts import privacy as accounts_privacy
from apps.accounts.models import Account, GoogleIdentity
from apps.core import consents
from apps.core.models import AuditEntry, OutgoingEmail, Person, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from conftest import PASSWORD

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
    for bad in ({"email_verified": False}, {"email_verified": "true"}, {"sub": ""}, {"email": ""}):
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
    assert OutgoingEmail.objects.filter(template="invitacio-compte", to_address=EMAIL).exists()


def test_only_personal_accounts_are_found(make_admin):  # noqa: F811
    admin = make_admin("administrator")
    GoogleIdentity.objects.create(account=admin, subject="g-1")
    assert google.linked_account("g-1") is None
    assert google.personal_account(admin.login) is None


def test_erasure_removes_the_google_link_and_export_only_says_it_exists(rf):
    person = Person.objects.create(first_name="Nura", origin=Person.Origin.WEB)
    account = Account.objects.create_personal(person, EMAIL, PASSWORD)
    google.link(account, "g-1", request=None)
    assert accounts_privacy.export(person)[0]["google_enllacat"] is True
    person.anonymous_ref, person.status = "A-0001", Person.Status.ANONYMISED
    person.save()
    accounts_privacy.anonymise(person, by=None)
    assert not GoogleIdentity.objects.exists()
