"""T-DX-195 i T-DX-196: «Continua amb Google» amb la «G» oficial allotjada al servidor i els colors
de les pautes de Google, el separador «o», la icona de la clau d'accés i les accions de cada clau
(«Canvia el nom…» plegat i «Treu»). Només dades inventades."""

import pytest
from django.test import Client
from django.urls import reverse

from apps.accounts.models import Passkey
from apps.accounts.security import AREA_PERSONAL
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .test_google_108 import fake, texts  # noqa: F401 (fixtures)
from .test_passkeys_108 import LIST, device, on  # noqa: F401 (fixtures)
from .test_passkeys_service_108 import account  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db

GOOGLE = '<button class="boto boto-google" type="submit"><img src="/static/img/marques/google-g.png" alt="" width="20" height="20">Continua amb Google</button>'  # noqa: E501
SEPARATOR = '<p class="separador-o">o</p>'


def test_the_google_button_has_the_official_g_and_the_separator(fake, texts):  # noqa: F811
    client = Client()
    for name in ("accounts:login", "accounts:signup"):
        html = client.get(reverse(name)).content.decode()
        assert GOOGLE in html and html.count(SEPARATOR) == 1


def test_without_alternatives_there_is_no_separator(db):
    assert SEPARATOR not in Client().get(reverse("accounts:login")).content.decode()


def test_the_passkey_button_has_the_key_icon(on):  # noqa: F811
    html = Client().get(reverse("accounts:login")).content.decode()
    assert SEPARATOR in html
    button = html[
        html.index("data-clau-entrada") : html.index("</button>", html.index("data-clau-entrada"))
    ]
    assert '<use href="/static/img/icones.svg#user-round-key"' in button


def test_each_passkey_has_a_folded_rename_and_a_small_remove(device, account, login_as):  # noqa: F811
    html = login_as(account, AREA_PERSONAL).get(LIST).content.decode()
    passkey = Passkey.objects.get()
    assert '<details class="altes-rebuig">' in html
    hidden = '<span class="visualment-amagat"> Mòbil</span>'
    assert f'<summary class="boto boto-petit">Canvia el nom…{hidden}' in html
    assert f'<label for="nom-{passkey.pk}">Nom nou</label>' in html
    assert f'<button class="boto boto-petit" type="submit">Treu{hidden}' in html
