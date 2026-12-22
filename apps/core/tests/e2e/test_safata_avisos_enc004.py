"""ENC-004 (P-1200 A; design-system §6.36): la safata d'avisos de debò, a l'àrea del soci i a
l'administració. La targeta de l'Inici i «Marca com a llegit», que no esborra
l'avís. Captures a 1280, 390 i 320 px. Dades inventades."""

import datetime

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from apps.core import business_settings, consents, notices
from apps.website import pages, schedule
from apps.website.tests.test_blocks_106 import block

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


# --- ENC-026 (MAN-37): avisos que no arribaven ---------------------------------------------------


def test_the_member_reads_the_new_legal_text_from_the_notice(
    page, live_server, builder, member, texts, review
):
    login_member(page, live_server, builder, member)
    consents.publish_text("membership_terms", "Condicions inventades, versió nova.", by=texts)
    page.goto(f"{live_server.url}/avisos/")
    notice = page.locator("details.apoderado-avis")
    expect(notice).to_have_count(1)
    notice.locator("summary").click()
    expect(notice).to_contain_text("No cal que tornis a acceptar res.")
    review("safata-text-legal")
    notice.locator('a[href="/socis/perfil/"]').click()
    expect(page.get_by_role("heading", name="Consentiments")).to_be_visible()
    text = page.locator("details", has_text="Condicions inventades, versió nova.")
    text.locator("summary").click()
    expect(text.get_by_text("Condicions inventades, versió nova.")).to_be_visible()
    review("perfil-text-vigent")


def test_the_treasurer_without_an_email_sees_the_money_change(page, live_server, texts, review):
    treasurer = make_admin("tresoreria.prova", "treasurer")
    treasurer.notification_email = ""
    treasurer.save()
    business_settings.change(
        "activities.homologation_fee_cents", 1500, treasurer, note="Acord inventat",
        effective_from=datetime.date(2099, 1, 1),
    )  # fmt: skip
    login_admin(page, live_server.url, treasurer.login)
    page.goto(f"{live_server.url}/gestio/avisos/")
    notice = page.locator("details.apoderado-avis")
    expect(notice).to_have_count(1)
    notice.locator("summary").click()
    expect(notice).to_contain_text("0,00 € → 15,00 €")
    review("safata-canvi-diners")
    notice.locator("a").click()
    expect(page).to_have_url(
        f"{live_server.url}/gestio/ajustos/activities/activities.homologation_fee_cents/"
    )


def test_enc_030_a_failed_scheduled_publication_is_told_in_the_tray(
    page, live_server, transactional_db, review
):
    """ENC-030 (d): l'avís diu què ha fallat i porta a les versions de la pàgina."""
    administrator = make_admin("administracio.prova", "administrator")
    web_page = pages.save_page(
        None, actor=administrator, slug="agenda-inventada", title="Agenda inventada"
    )[0]
    pages.save_draft(web_page, [block("heading", text="Un")], administrator)
    run_at = timezone.now() + datetime.timedelta(minutes=5)
    schedule.schedule(web_page, "publish", run_at, administrator)
    pages.save_draft(web_page, [block("heading", text="Dos")], administrator)
    schedule.run_due(run_at)

    login_admin(page, live_server.url, administrator.login)
    page.goto(f"{live_server.url}/gestio/avisos/")
    notice = page.locator("details.apoderado-avis")
    notice.locator("summary").click()
    expect(notice.locator("summary")).to_contain_text("No s'ha pogut publicar «Agenda inventada»")
    expect(notice.get_by_text("L'esborrany ha canviat")).to_be_visible()
    review("safata-publicacio-fallida")
    notice.get_by_role("link").click()
    expect(page.get_by_text("No s'ha pogut fer").first).to_be_visible()
