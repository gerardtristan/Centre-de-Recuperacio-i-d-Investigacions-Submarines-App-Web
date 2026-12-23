"""Casella «No vull rebre informació d'activitats del C.R.I.S.» a «Crea el compte» i al compte nou
amb Google (T-M07-36e; decisió 108, C.3; P-693), com a «Fer-se soci» (T-M07-36d): surt sempre,
també amb `website.client_exception_enabled` apagat; marcada, es desa el «no» del correu amb el
servei del 07 (`website.clients`). Només dades inventades."""

import re

import pytest
from django.test import Client

from apps.accounts import google
from apps.accounts.models import Account
from apps.accounts.tests.test_google_108 import EMAIL as GOOGLE_EMAIL
from apps.accounts.tests.test_google_108 import SIGNUP as GOOGLE_SIGNUP
from apps.accounts.tests.test_google_108 import _google, fake  # noqa: F401 (fixture)
from apps.accounts.tests.test_signup_108 import EMAIL, URL, _data, texts  # noqa: F401 (fixture)
from apps.core import consents
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import clients

pytestmark = pytest.mark.django_db
LABEL = "No vull rebre informació d&#x27;activitats del C.R.I.S."


def _box(html):
    """L'etiqueta `<input>` de la casella (cap «checked»: surt sense marcar)."""
    assert LABEL in html
    return re.search(rf'<input[^>]*name="{clients.FIELD}"[^>]*>', html).group(0)


def test_the_box_is_always_there_and_unticked(texts):  # noqa: F811
    assert not clients.enabled()  # apagat per defecte: la casella surt igualment
    html = Client().get(URL).content.decode()
    assert "checked" not in _box(html)


def test_unticked_nothing_is_saved(texts):  # noqa: F811
    assert Client().post(URL, _data()).status_code == 303
    assert not clients.objected(EMAIL)


def test_ticked_the_no_is_saved(texts):  # noqa: F811
    assert Client().post(URL, _data(**{clients.FIELD: "on"})).status_code == 303
    assert clients.objected(EMAIL)


def test_ticked_with_an_email_that_already_has_an_account_the_no_is_saved_too(texts):  # noqa: F811
    Client().post(URL, _data())
    assert Client().post(URL, _data(**{clients.FIELD: "on"})).status_code == 303
    assert clients.objected(EMAIL)  # es desa sempre, sense dir res


def _google_signup(client, fake, **extra):  # noqa: F811
    _google(client, fake)
    versions = ";".join(f"{k}:{t.version}" for k, t in google.signup.current_texts().items())
    data = {"first_name": "Nura", "last_name": "Blau Fons", "accept_privacy": "on",
            "text_versions": versions, **extra}  # fmt: skip
    return client.post(GOOGLE_SIGNUP, data)


def test_google_signup_has_the_box_and_saves_the_no(fake, texts):  # noqa: F811
    client = Client()
    _google(client, fake)
    html = client.get(GOOGLE_SIGNUP).content.decode()
    assert "checked" not in _box(html)
    _google_signup(Client(), fake, **{clients.FIELD: "on"})
    assert clients.objected(GOOGLE_EMAIL)


def test_google_signup_with_both_boxes_the_no_wins(fake, texts):  # noqa: F811
    """P-1076 A (decisió 130): la casella també val per al butlletí."""
    _google_signup(Client(), fake, accept_newsletter="on", **{clients.FIELD: "on"})
    person = Account.objects.get(login=GOOGLE_EMAIL).person
    assert consents.has_consent(person, "privacy")
    assert not consents.has_consent(person, "newsletter")


def test_google_signup_unticked_nothing_is_saved(fake, texts):  # noqa: F811
    _google_signup(Client(), fake)
    assert not clients.objected(GOOGLE_EMAIL)
