"""Remeses al navegador (T-M05b-09 i 10; C5, B3; P-M05b-E, passos 1 a 5): el tresorer
previsualitza la remesa, la confirma (els avisos previs surten per la cua), en veu el detall amb
l'IBAN emmascarat, descarrega el fitxer pain.008, la marca com a enviada i casa l'abonament del
banc (T-M05b-11b); o l'anul·la amb motiu (ENC-081). Pantalles a 1280, 390 i 320 px (clar i fosc).
Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.accounts.models import Account
from apps.core import audit, mail
from apps.core.models import LegalText
from apps.members import member_requests, services
from apps.members.models import AnnualFee
from apps.members.tests.test_cards import make_member
from apps.payments import attempts, remittances, sepa_xml
from apps.payments.models import MandateBankAccount
from apps.payments.tests.test_no_double_charge_enc091 import proposed_transfer, to_review
from apps.payments.tests.test_remittance_settlement import bank_line
from apps.payments.tests.test_remittances import collection_date, iban, new_member
from conftest import PASSWORD

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def two_fees(settings):
    settings.SEPA_CREDITOR_IDENTIFIER = "ES00ZZZ00000000"
    settings.CLUB_IBAN_TRANSFERENCIES = iban(999)
    text = LegalText.objects.create(kind="sepa_mandate", version=1, content="Text de prova.")
    holder = make_member(first="Signant", number=9999, document="99999999R")
    signer = Account.objects.create_personal(holder.person, "signant@example.org", PASSWORD)
    new_member(427, signer=signer, text=text, cents=3500)
    new_member(311, signer=signer, text=text)


def test_treasurer_previews_confirms_and_downloads_a_remittance(
    page, live_server, transactional_db, settings, review, page_checks
):
    two_fees(settings)
    new_member(502, mandate=False)
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    # Hi arriba pel menú (T-DX-47): l'entrada només surt amb B3.
    entry = menu_entry(page, "Remeses i retornats")  # T-DX-332: la primera de dues pestanyes
    entry.click()
    expect(page.get_by_role("heading", name="Remeses", exact=True)).to_be_visible()
    expect(page).to_have_url(f"{live_server.url}/{settings.ADMIN_URL_PATH}/pagaments/remeses/")
    expect(entry).to_have_attribute("aria-current", "page")
    expect(page.get_by_text("Hi ha 2 socis amb la domiciliació activa.")).to_be_visible()
    review("remeses-cap")
    page.get_by_label("Període").fill("2026-12")
    page.get_by_role("button", name="Previsualitza").click()

    expect(page.get_by_text("125,00 €")).to_be_visible()
    expect(page.get_by_text("Sense mandat actiu")).to_be_visible()
    expect(page.get_by_role("alert")).to_contain_text("Es crearan 2 rebuts")
    review("remeses-previsualitzacio")
    page.get_by_role("button", name="Sí, crea la remesa").click()

    expect(page.get_by_role("status")).to_contain_text("Remesa creada")
    expect(page.get_by_text("Avisada")).to_be_visible()
    expect(page.get_by_text("ES … 0427")).to_be_visible()
    assert iban(427) not in page.content()
    review("remeses-detall")

    page_checks.expect_download(f"/{settings.ADMIN_URL_PATH}/pagaments/remeses/")
    with page.expect_download() as download:
        page.get_by_role("button", name="Descarrega el fitxer pain.008").click()
    assert download.value.suggested_filename.endswith("-pain.008.001.02.xml")

    # Pas 6: enviada al banc, amb la confirmació de l'esborrat (044).
    page.reload()
    page.get_by_label("He esborrat el fitxer del dispositiu").check()
    page.get_by_role("button", name="Marca com a enviada al banc").click()
    expect(page.get_by_role("status")).to_contain_text("enviada al banc")

    # Pas 8: l'abonament arriba a l'extracte i el tresorer el casa (CA-T16.1).
    bank_line(12500, treasurer)
    page.get_by_role("button", name="Cerca l'abonament").click()
    page.get_by_role("button", name="Casa aquesta línia").click()
    expect(page.get_by_role("alert")).to_contain_text("2 quotes passen a pagades")
    review("remeses-abonament-confirma")
    page.get_by_role("button", name="Sí, casa l'abonament").click()
    expect(page.get_by_role("status")).to_contain_text("Abonament casat")
    expect(page.get_by_text("Liquidada")).to_be_visible()

    # ENC-053: quan l'IBAN d'un mandat antic ja s'ha destruït, la remesa es continua obrint.
    MandateBankAccount.objects.filter(mandate__member__member_number=427).delete()
    page.reload()
    expect(page.get_by_text("Ja no es conserva")).to_be_visible()
    expect(page.get_by_text("ES … 0311")).to_be_visible()
    review("remeses-iban-destruit")


def test_enc_081_a_rejected_remittance_is_cancelled_and_created_again(
    page, live_server, transactional_db, settings, review
):
    two_fees(settings)
    treasurer = make_admin("tresoreria.prova", "treasurer")
    remittance = remittances.build_remittance("2026-12", collection_date(), treasurer)
    sepa_xml.remittance_file(remittance, treasurer)
    remittances.mark_remittance_sent(remittance, file_deleted=True, by=treasurer)
    mail.deliver(remittance.items.first().prenotice_email_id)  # l'altre avís encara és a la cua

    login_admin(page, live_server.url, treasurer.login)
    index = f"{live_server.url}/{settings.ADMIN_URL_PATH}/pagaments/remeses/"
    page.goto(f"{index}{remittance.pk}/")
    review("remesa-enviada")
    page.get_by_role("link", name="Anul·la la remesa").click()
    expect(page.get_by_text("anul·la'l primer allà")).to_be_visible()
    expect(page.get_by_text("1 soci ja ha rebut l'avís")).to_be_visible()
    review("remesa-anulla")
    page.get_by_role("button", name="Sí, anul·la la remesa").click()  # sense motiu, no
    expect(page.get_by_text("Cal un motiu per anul·lar la remesa.").first).to_be_visible()
    page.get_by_label("Motiu").fill("El banc l'ha rebutjada sencera")
    page.get_by_label("He comprovat al banc que no n'ha abonat cap part").check()
    page.get_by_role("button", name="Sí, anul·la la remesa").click()
    expect(page.get_by_role("status")).to_contain_text("Remesa anul·lada")
    expect(page.get_by_role("cell", name="Sense avís")).to_have_count(1)  # ENC-091
    review("remesa-anullada")

    # Les dues quotes tornen a entrar en una remesa nova; al llistat, totes dues amb l'estat.
    page.goto(index)
    page.get_by_label("Període", exact=True).fill("2026-12 b")
    page.get_by_role("button", name="Previsualitza").click()
    expect(page.get_by_role("alert")).to_contain_text("Es crearan 2 rebuts")
    page.get_by_role("button", name="Sí, crea la remesa").click()
    expect(page.get_by_role("status")).to_contain_text("Remesa creada")
    page.goto(index)
    expect(page.get_by_role("row", name="2026-12", exact=False)).to_have_count(2)
    expect(page.get_by_text("Anul·lada", exact=False)).to_have_count(1)
    review("remeses-llistat")


def test_enc_091_the_preview_says_why_a_fee_may_be_paid_already(
    page, live_server, transactional_db, settings, review
):
    two_fees(settings)
    treasurer = make_admin("tresoreria.prova", "treasurer")
    first, second = AnnualFee.objects.order_by("member__member_number")
    proposed_transfer(first.charge, treasurer)
    attempt = to_review(second.charge)

    login_admin(page, live_server.url, treasurer.login)
    index = f"{live_server.url}/{settings.ADMIN_URL_PATH}/pagaments/remeses/"
    page.goto(index)
    page.get_by_label("Període").fill("2026-12")
    page.get_by_role("button", name="Previsualitza").click()
    expect(page.get_by_text(str(attempts.TRANSFER_PROPOSED))).to_be_visible()
    expect(page.get_by_text(str(attempts.UNDER_REVIEW))).to_be_visible()
    review("remesa-potser-pagades")

    by = audit.system("proves")
    attempts.transition(attempt, "failed", by=by, reason="El banc no l'ha cobrat")
    page.goto(index)
    page.get_by_label("Període").fill("2026-12")
    page.get_by_role("button", name="Previsualitza").click()
    expect(page.get_by_role("alert")).to_contain_text("Es crearà 1 rebut")


def test_enc_082_a_leave_goes_on_with_the_fee_in_a_remittance(
    page, live_server, transactional_db, settings, review, monkeypatch
):
    due = services.local_today() + datetime.timedelta(days=5)  # venç després de la baixa
    monkeypatch.setattr("apps.payments.tests.test_remittances.due_today", lambda: due)
    two_fees(settings)
    treasurer = make_admin("tresoreria.prova", "treasurer")
    remittance = remittances.build_remittance("2026-12", collection_date(), treasurer)
    sepa_xml.remittance_file(remittance, treasurer)
    remittances.mark_remittance_sent(remittance, file_deleted=True, by=treasurer)
    secretary = make_admin("secretaria.prova", "secretary")
    fee = AnnualFee.objects.get(member__member_number=427)
    leave = member_requests.request_leave(fee.member, by=secretary, reason="Canvi de ciutat")

    login_admin(page, live_server.url, secretary.login)
    page.goto(live_server.url + reverse("administration:member_request_detail", args=[leave.pk]))
    expect(page.get_by_text("Una que ja és en una remesa s'espera")).to_be_visible()
    review("baixa-amb-la-quota-a-la-remesa")
    page.get_by_label("Data efectiva de la baixa").fill(services.local_today().isoformat())
    page.get_by_role("button", name="Valida la baixa").click()
    expect(page.get_by_role("status")).to_be_visible()
    fee = AnnualFee.objects.select_related("charge", "member").get(pk=fee.pk)
    assert (fee.member.status, fee.charge.status) == ("left", "pending")
