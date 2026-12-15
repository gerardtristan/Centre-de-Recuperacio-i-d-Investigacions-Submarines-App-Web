"""Capçalera pública (T-DX-244; auditoria T-DX-220, P2 «Web pública»): «Entra» i «Fes-te soci» per a
qui no ha entrat; ni a l'entrada ni a l'administració; «Fes-te soci», només amb els textos legals
vigents i fora del formulari mateix. Només dades inventades."""

import re

import pytest
from django.conf import settings
from django.test import Client
from django.urls import reverse

from apps.core import consents
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.join import REQUIRED_TEXTS

pytestmark = pytest.mark.django_db
HEADER = re.compile(r'<div class="capcalera-accions">(.*?)</div>', re.S)


@pytest.fixture
def texts(make_admin):  # noqa: F811
    publisher = make_admin("administrator")
    for kind in REQUIRED_TEXTS:
        consents.publish_text(kind, f"Text de prova: {kind}.", by=publisher)


def actions(url, client=None):
    found = HEADER.search((client or Client()).get(url).content.decode())
    return found.group(1) if found else None


def test_a_visitor_sees_join_and_login_on_a_public_page(texts):
    html = actions(reverse("website:help"))
    assert f'href="{reverse("members:join")}"' in html and "Fes-te soci" in html
    assert f'href="{reverse("accounts:login")}"' in html and "Entra" in html


def test_without_the_legal_texts_join_is_not_offered():
    html = actions(reverse("website:help"))
    assert "Fes-te soci" not in html and "Entra" in html


def test_the_join_form_does_not_offer_itself(texts):
    html = actions(reverse("members:join"))
    assert "Fes-te soci" not in html and "Entra" in html


def test_no_actions_on_the_sign_in_pages_nor_in_the_administration(texts):
    assert actions(reverse("accounts:login")) is None
    assert actions(reverse("accounts:signup")) is None
    assert actions(f"/{settings.ADMIN_URL_PATH}/entrar/") is None


def test_no_actions_with_a_session(texts, make_admin):  # noqa: F811
    client = Client()
    client.force_login(make_admin("secretary"))
    assert actions(reverse("website:help"), client) is None
