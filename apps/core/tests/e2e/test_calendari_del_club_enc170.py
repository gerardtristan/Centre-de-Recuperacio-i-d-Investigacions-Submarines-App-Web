"""ENC-170 (decisió 134) al navegador: el calendari del club. Pantalles a 1280 i 390 px. Dates i
noms d'exemple."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_secretary_keeps_the_calendar(page, live_server, transactional_db, review):
    account = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, account.login)
    page.goto(f"{live_server.url}{reverse('administration:settings')}")
    page.get_by_role("link", name="Calendari del club").click()
    expect(page.get_by_text("Encara no hi ha cap dia.")).to_be_visible()

    text = page.get_by_label("Llista de dies")
    text.fill("26/03/2027 Divendres Sant\n31/02/2027 No existeix")
    page.get_by_role("button", name="Afegeix la llista").click()
    expect(page.get_by_text("Línia 2:")).to_be_visible()
    review("llista-amb-un-error")
    text.fill("26/03/2027 Divendres Sant\n29/03/2027 Dilluns de Pasqua")
    page.get_by_role("button", name="Afegeix la llista").click()
    expect(page.get_by_text("2 dies afegits.")).to_be_visible()

    page.get_by_label("Data").fill("2027-12-25")
    page.get_by_label("Nom", exact=True).fill("Nadal")
    page.get_by_label("Es repeteix cada any").first.check()
    page.get_by_role("button", name="Afegeix el dia").click()
    expect(page.get_by_text("25/12, cada any")).to_be_visible()
    review("calendari-del-club")
    row = page.get_by_role("row", name="Dilluns de Pasqua")
    row.get_by_role("button", name="Treu").click()
    expect(page.get_by_text("«Dilluns de Pasqua» ja no és al calendari.")).to_be_visible()
