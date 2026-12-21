"""ENC-004 (P-1200 A; design-system §6.36): la safata d'avisos de debò, a l'àrea del soci i a
l'administració. La targeta de l'Inici, el número al menú, i «Marca com a llegit», que no esborra
l'avís. Captures a 1280, 390 i 320 px. Dades inventades."""

import pytest
from playwright.sync_api import expect

from apps.core import notices

from .conftest import login_admin, make_admin
from .test_safata_avisos_dx336 import login_member

pytestmark = pytest.mark.e2e


def test_member_tray_home_card_menu_and_mark_read(page, live_server, builder, member, review):
    login_member(page, live_server, builder, member)
    account = member.person.accounts.get(kind="personal")
    notices.create(account, "Canvi d'hora en una sortida", "Text inventat: una hora més tard.")
    notices.create(account, "La teva quota es renova aviat", "Text inventat.", url="/socis/quotes/")
    page.goto(f"{live_server.url}/")
    card = page.locator("section.safata")
    expect(card.locator(".safata-comptador")).to_have_text("2 sense llegir")
    expect(card.locator(".safata-fila")).to_have_count(2)
    expect(page.get_by_label("Més opcions · hi ha avisos sense llegir")).to_have_count(1)
    review("inici-soci-amb-avisos")

    page.goto(f"{live_server.url}/avisos/")
    items = page.locator("details.apoderado-avis")
    expect(items).to_have_count(2)
    first = items.first
    first.locator("summary").click()
    expect(first.locator(".estat-info")).to_have_text("Nou")  # obrir-lo no el marca
    review("safata-soci")
    first.get_by_role("button", name="Marca com a llegit").click()
    expect(page.locator(".safata-capcalera .safata-comptador")).to_have_text("1 sense llegir")
    expect(page.locator("details.apoderado-avis")).to_have_count(2)  # no s'esborra
    expect(page.locator(".es-llegit .estat-neutre")).to_have_text("Llegit")


def test_admin_tray_shows_only_the_admin_accounts_notices(page, live_server, review):
    administrator = make_admin("administracio.prova", "administrator")
    notices.create(administrator, "Revisió de material pendent", "Text inventat.")
    login_admin(page, live_server.url, administrator.login)
    expect(page.locator("section.safata .safata-fila")).to_have_count(1)
    review("inici-admin-amb-avisos")
    page.goto(f"{live_server.url}/gestio/avisos/")
    expect(page.locator("#barra-lateral")).to_be_visible()
    expect(page.locator("details.apoderado-avis")).to_have_count(1)
    review("safata-admin")
