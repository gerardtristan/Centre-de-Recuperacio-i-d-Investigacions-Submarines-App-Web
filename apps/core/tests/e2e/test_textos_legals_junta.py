"""La versió de la junta dels textos legals (T-M01-16b; decisió 115) al formulari «Fer-se soci», on
la persona els llegeix: cada casella porta la versió nova i el text s'obre sencer en una finestra.
Captures a 1280 i 390 px. Només dades inventades."""

import pytest
from playwright.sync_api import expect

from apps.core import consents

from .conftest import login_visitor

pytestmark = pytest.mark.e2e


def test_the_join_form_shows_the_board_versions(page, live_server, texts, capture):
    consents.publish_board_texts(by=texts)  # sobre les versions de prova del `texts`

    login_visitor(page, live_server.url)  # «Fer-se soci» demana sessió (T-M01-53)
    expect(page.get_by_role("link", name="Política de privacitat")).to_be_visible()
    expect(page).to_have_url(f"{live_server.url}/fer-se-soci/")
    expect(page.get_by_text("(versió 2)").first).to_be_visible()
    capture("formulari")

    page.get_by_role("link", name="Política de privacitat").click()
    dialog = page.get_by_role("dialog", name="Política de privacitat")
    expect(dialog).to_be_visible()
    expect(dialog).to_contain_text("cris@cris1954.cat")
    expect(dialog).to_contain_text("www.aepd.es")
    capture("politica-de-privacitat")
