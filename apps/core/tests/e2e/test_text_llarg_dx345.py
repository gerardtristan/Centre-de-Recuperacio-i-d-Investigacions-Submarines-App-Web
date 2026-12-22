"""T-DX-345: un enllaç llarg al text d'un correu no desplaça la pàgina de costat a 320 px, ni a la
fitxa de l'ajust (historial) ni a la vista prèvia. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import business_settings
from apps.core.models import Setting
from apps.core.texts import EMAILS

from .conftest import login_admin

pytestmark = pytest.mark.e2e

KEY = next(key for key in EMAILS if key.endswith("baixa-efectiva"))
LINK = "https://www.cris1954.cat/" + "enllacinventatmoltllarg" * 5
TEXT = f"Assumpte inventat\n\nDes del {{data}}. Més a {LINK}"


def test_a_long_link_in_an_email_text_fits_at_320(page, live_server, texts, review):
    business_settings.change(KEY, TEXT, texts, "Prova")
    detail = reverse(
        "administration:setting_detail", args=[Setting.objects.get(key=KEY).module, KEY]
    )
    login_admin(page, live_server.url, texts.login)
    page.goto(f"{live_server.url}{detail}")
    review("text-llarg-fitxa")
    # A l'escriptori, la columna del text no encongeix «Qui» fins a partir el nom d'usuari.
    assert page.locator("td .codi").evaluate("e => e.getClientRects().length") == 1
    page.get_by_role("button", name="Vista prèvia").click()
    expect(page.get_by_role("region", name="Vista prèvia amb dades inventades")).to_be_visible()
    review("text-llarg-previa")
