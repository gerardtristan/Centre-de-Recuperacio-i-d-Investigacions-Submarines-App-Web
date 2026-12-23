"""ENC-071 (P-302 B, decisió 131): el tresorer canvia els dies de l'avís previ del cobrament amb la
targeta guardada, i l'administrador en mira el text amb dades d'exemple. Pantalles a 1280, 390 i
320 px. Només dades inventades."""

import pytest
from playwright.sync_api import expect

from apps.core import business_settings
from apps.payments import checkout

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e
DAYS = "Dies abans de cobrar una quota amb la targeta guardada en què s'avisa el soci"


def test_the_treasurer_changes_the_days_of_the_card_notice(page, live_server, review):
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de pagaments").click()
    page.get_by_role("link", name=f"Canvia: {DAYS}").click()
    page.get_by_label("Valor nou").fill("0")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()
    page.get_by_label("Valor nou").fill("7")
    page.get_by_label("Nota").fill("Prova inventada")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    review("dies")
    assert business_settings.get(checkout.PRENOTICE_DAYS) == 7


def test_the_administrator_previews_the_text_of_the_card_notice(page, live_server, review):
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Textos dels correus: pagaments").click()
    name = "Canvia: Avís abans de cobrar la quota amb la targeta guardada"
    page.get_by_role("link", name=name).click()
    page.get_by_role("button", name="Vista prèvia").click()
    expect(page.get_by_text("Targeta: acabada en 0000").first).to_be_visible()
    review("text")
