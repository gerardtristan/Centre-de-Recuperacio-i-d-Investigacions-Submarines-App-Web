"""Segona revisió de la pila del compte ràpid (T-M01-53c; decisió 108, C i D): la purga dels comptes
pendents no toca res que no hagi creat «Crea el compte», compta des de l'últim enllaç i no es creua
amb la confirmació; qui confirma des d'un altre navegador dona ell mateix els consentiments i el
nom; l'enllaç per entrar demana el correu sencer en un navegador que no l'ha demanat; i l'alta fa
la mateixa feina de càlcul a totes les branques. Només dades inventades."""

from datetime import timedelta

import pytest
from django.contrib.auth.hashers import MD5PasswordHasher
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts import email_links, signup, tokens
from apps.accounts.models import Account
from apps.core import consents
from apps.core.models import Consent, LegalText, OutgoingEmail, Person, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import newsletter
from apps.website.models import NewsletterSubscription
from conftest import PASSWORD

pytestmark = pytest.mark.django_db
URL = reverse("accounts:signup")
EMAIL = "nura.blau@example.org"
NEW = "contrasenya-de-proves-1954-nova"  # noqa: S105 gitleaks:allow (dada inventada)


@pytest.fixture
def texts(make_admin):  # noqa: F811
    publisher = make_admin("administrator")
    for kind in ("privacy", "newsletter"):
        consents.publish_text(kind, f"Text de prova: {kind}.", by=publisher)


def _versions():
    return ";".join(f"{k}:{t.version}" for k, t in signup.current_texts().items())


def _data(**overrides):
    data = {"first_name": "Atacant", "last_name": "Inventat", "email": EMAIL, "password": PASSWORD,
            "accept_privacy": "on", "text_versions": _versions()}  # fmt: skip
    data.update(overrides)
    return {k: v for k, v in data.items() if v is not None}


def _expire(account, hours=49):
    old = timezone.now() - timedelta(hours=hours)
    Account.objects.filter(pk=account.pk).update(created_at=old)
    OutgoingEmail.objects.filter(person=account.person).update(created_at=old)


# --- (1) La purga no toca res d'una altra persona ----------------------------------------------


def test_the_purge_never_touches_a_subscriber_with_the_same_address(texts):
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    text = LegalText.objects.get(kind="newsletter")
    subscription, _ = newsletter.subscribe(EMAIL, legal_text=text)
    newsletter.send_confirmation(subscription)
    newsletter.confirm(subscription.token)
    sent = OutgoingEmail.objects.get(to_address=EMAIL)  # la confirmació del subscriptor
    Client().post(URL, _data())  # algú crea el compte amb la seva adreça
    account = Account.objects.get(login=EMAIL)
    _expire(account)
    signup.purge_expired()
    subscription.refresh_from_db()
    assert (subscription.email, subscription.status) == (
        EMAIL,
        NewsletterSubscription.Status.CONFIRMED,
    )
    sent.refresh_from_db()
    assert sent.to_address == EMAIL


def test_the_purge_skips_a_person_with_anything_else(texts):
    Client().post(URL, _data())
    account = Account.objects.get(login=EMAIL)
    # La secretaria hi ha afegit el document: ja no és només el que ha creat aquesta pantalla.
    Person.objects.filter(pk=account.person_id).update(
        id_document_type="dni", id_document_number="00000000T"
    )
    _expire(account)
    assert signup.purge_expired() == 0
    account.refresh_from_db()
    assert account.status == Account.Status.PENDING
    assert account.person.status == Person.Status.ACTIVE and account.person.id_document_number


def test_the_purge_does_not_call_the_modules(texts, monkeypatch):
    from apps.core import privacy as core_privacy

    Client().post(URL, _data())
    account = Account.objects.get(login=EMAIL)
    _expire(account)
    called = []
    monkeypatch.setattr(core_privacy, "anonymise_person", lambda *a, **k: called.append(a))
    assert signup.purge_expired() == 1
    assert not called
    account.refresh_from_db()
    assert account.status == Account.Status.DISABLED and account.login != EMAIL
    assert account.person.status == Person.Status.ANONYMISED and not account.person.contact_email


# --- (2) El termini compta des de l'últim enllaç enviat ----------------------------------------


def test_the_deadline_counts_from_the_last_link_sent(texts):
    Client().post(URL, _data())
    account = Account.objects.get(login=EMAIL)
    _expire(account)
    email_links.send_verification(account)  # un enllaç nou, d'ara
    assert signup.purge_expired() == 0
    account.refresh_from_db()
    assert account.status == Account.Status.PENDING


# --- (3) La purga torna a llegir el compte bloquejat ---------------------------------------------


def test_the_purge_rereads_the_account_locked_and_still_pending(texts):
    Client().post(URL, _data())
    account = Account.objects.get(login=EMAIL)
    _expire(account)
    with CaptureQueriesContext(connection) as queries:
        signup.purge_expired()
    locked = [
        q["sql"]
        for q in queries.captured_queries
        if "FOR UPDATE" in q["sql"] and 'FROM "accounts_account"' in q["sql"]
    ]
    assert any('"status" = ' in sql and '"id" = ' in sql for sql in locked)


# --- (4) Qui confirma des d'un altre navegador dona ell mateix els consentiments --------------


def _verify(client, account, data=None):
    session = client.session
    session[email_links.VERIFY_SESSION_KEY] = tokens.make_token(account, tokens.VERIFY_EMAIL)
    session.save()
    if data is None:
        return client.get(reverse("accounts:verify_email"))
    return client.post(reverse("accounts:verify_email"), data)


def _victim_data(**overrides):
    data = {"new_password1": NEW, "new_password2": NEW, "first_name": "Nura",
            "last_name": "Blau Fons", "accept_privacy": "on",
            "text_versions": _versions()}  # fmt: skip
    data.update(overrides)
    return {k: v for k, v in data.items() if v is not None}


def test_from_another_browser_the_consents_and_name_are_asked_again(texts):
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    Client().post(URL, _data(accept_newsletter="on"))  # l'atacant marca el butlletí
    account = Account.objects.get(login=EMAIL)
    victim = Client()
    page = _verify(victim, account).content.decode()
    assert 'name="accept_privacy"' in page and 'name="first_name"' in page
    assert 'name="accept_newsletter" id="id_accept_newsletter">' in page  # sense marcar
    assert "Atacant" not in page
    _verify(victim, account, _victim_data())
    account.refresh_from_db()
    person = account.person
    assert account.status == Account.Status.ACTIVE
    assert (person.first_name, person.last_name) == ("Nura", "Blau Fons")
    assert not consents.has_consent(person, "newsletter")
    assert not NewsletterSubscription.objects.exists()
    last_privacy = Consent.objects.filter(person=person, legal_text__kind="privacy").last()
    assert last_privacy.action == Consent.Action.GRANTED
    assert Consent.objects.filter(
        person=person, legal_text__kind="privacy", action=Consent.Action.WITHDRAWN
    ).exists()  # la de l'alta, retirada


def test_from_another_browser_privacy_must_be_accepted(texts):
    Client().post(URL, _data())
    account = Account.objects.get(login=EMAIL)
    _verify(Client(), account, _victim_data(accept_privacy=None))
    account.refresh_from_db()
    assert account.status == Account.Status.PENDING


def test_from_another_browser_the_victim_can_subscribe_herself(texts):
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    Client().post(URL, _data())
    account = Account.objects.get(login=EMAIL)
    _verify(Client(), account, _victim_data(accept_newsletter="on"))
    assert NewsletterSubscription.objects.get().status == NewsletterSubscription.Status.CONFIRMED


# --- (5) Entrar per correu des d'un navegador que no l'ha demanat ------------------------------


@pytest.fixture
def login_enabled(settings):
    settings.PERSONAL_EMAIL_LOGIN_ENABLED = True


@pytest.fixture
def active(db):
    person = Person.objects.create(first_name="Nura", origin=Person.Origin.WEB)
    account = Account.objects.create_personal(person, EMAIL, PASSWORD)
    account.status = Account.Status.ACTIVE
    account.save()
    return account


def _open(client, account):
    client.get(
        reverse("accounts:email_login_link", args=[tokens.make_token(account, tokens.EMAIL_LOGIN)])
    )


def test_another_browser_must_type_the_whole_address(login_enabled, active):
    for posted in ({}, {"email": "altra@example.org"}):
        client = Client()
        _open(client, active)
        assert 'name="email"' in client.get(reverse("accounts:email_login")).content.decode()
        client.post(reverse("accounts:email_login"), posted)
        assert "_auth_user_id" not in client.session
    client = Client()
    _open(client, active)
    response = client.post(reverse("accounts:email_login"), {"email": "Nura.Blau@example.org"})
    assert response["Location"] == reverse("core:home")


def test_the_browser_that_asked_for_the_link_only_presses_the_button(login_enabled, active):
    client = Client()
    client.post(reverse("accounts:email_login_request"), {"email": EMAIL})
    _open(client, active)
    assert 'name="email"' not in client.get(reverse("accounts:email_login")).content.decode()
    assert client.post(reverse("accounts:email_login"))["Location"] == reverse("core:home")


# --- (6) La mateixa feina de càlcul a totes les branques de l'alta -----------------------------


class CountingHasher(MD5PasswordHasher):
    calls = 0

    def encode(self, password, salt):
        type(self).calls += 1
        return super().encode(password, salt)


@pytest.mark.parametrize("branch", ["new", "active", "pending", "known", "limited"])
def test_every_signup_branch_hashes_the_password_once(texts, settings, branch):
    settings.PASSWORD_HASHERS = [f"{__name__}.CountingHasher"]
    if branch in ("active", "pending"):
        person = Person.objects.create(first_name="Ja", origin=Person.Origin.WEB)
        account = Account.objects.create_personal(person, EMAIL, PASSWORD)
        Account.objects.filter(pk=account.pk).update(
            status=Account.Status.ACTIVE if branch == "active" else Account.Status.PENDING
        )
    elif branch == "known":
        Person.objects.create(first_name="Ja", origin=Person.Origin.IN_PERSON, contact_email=EMAIL)
    elif branch == "limited":
        settings.JOIN_FORM_RECIPIENT_MAX_PER_DAY = 0
        person = Person.objects.create(first_name="Ja", origin=Person.Origin.WEB)
        Account.objects.create_personal(person, EMAIL, PASSWORD)
    CountingHasher.calls = 0
    assert Client().post(URL, _data()).status_code == 303
    assert CountingHasher.calls == 1
