"""ENC-168: la pantalla de signatures és només per a una sessió d'administració, només llegeix i
porta el correu i el logotip del club."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db


def test_any_admin_gets_the_club_email_and_logo(make_admin, login_as, settings):  # noqa: F811
    settings.PUBLIC_SITE_URL = "https://cris1954.cat"
    client = login_as(make_admin("secretary"), AREA_ADMIN)
    url = reverse("administration:signatures")
    page = client.get(url).content.decode()
    assert 'data-af="correu"' in page and f'value="{settings.EMAIL_REPLY_TO}"' in page
    assert 'data-logo="https://cris1954.cat/static/img/marca/cris-correu-192.png"' in page
    assert client.post(url).status_code == 405


def test_without_an_admin_session_there_is_no_screen(client, login_as, personal_account):
    url = reverse("administration:signatures")
    assert client.get(url).status_code in (302, 404)
    assert login_as(personal_account, AREA_PERSONAL).get(url).status_code in (302, 404)
