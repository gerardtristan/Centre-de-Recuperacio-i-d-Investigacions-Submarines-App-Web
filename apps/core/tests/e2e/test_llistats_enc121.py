"""ENC-121 (decisió 134): els llistats de tresoreria i de pagaments amb el servei comú, al
navegador. Només dades inventades."""

from datetime import date

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Person
from apps.members.tests.test_cards import make_member
from apps.payments.models import DirectDebitRemittance
from apps.payments.tests.test_payments_list import fee
from apps.treasury.references import transfer_reference
from apps.treasury.tests.test_reconciliation import lines
from apps.treasury.tests.test_record_income import new_transit, paid, record

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def person(first, last="García Inventat"):
    return Person.objects.create(first_name=first, last_name=last, origin="web")


def search(page, label, text):
    page.get_by_label(label).fill(text)
    page.get_by_role("button", name="Filtra").click()


def test_movements(page, live_server, transactional_db, review):
    new_transit()
    for amount in (9000, 123450):
        record(paid(person("Núria"), amount=amount))
    treasurer = make_admin("tresoreria.llistats", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    url = f"{live_server.url}{reverse('administration:treasury_movements')}"
    page.goto(url)
    expect(page.locator("#llistat-resum")).to_have_text("2 moviments")
    review("moviments")
    search(page, "Concepte, import o referència", "1.234,50")
    expect(page.locator("#llistat-resum")).to_have_text("1 moviment")
    page.get_by_role("columnheader", name="Import").get_by_role("button").click()
    expect(page.locator("th[aria-sort=ascending]")).to_contain_text("Import")
    assert page.url == f"{url}?ordre=import"
    # L'exportació porta el que s'ha buscat, i no surt a l'adreça.
    export = page.locator(f"form[action='{reverse('administration:treasury_export')}']")
    expect(export.locator("input[name=q]")).to_have_value("1.234,50")
    review("moviments-cerca")


def test_the_reconciliation_panel_and_the_keys_work_after_a_search(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresoreria.llistats", "treasurer")
    quota = fee(person("Núria"), "Quota 2027 (prova)")
    lines(
        treasurer,
        (9000, f"TRANSF {transfer_reference(quota)}"),
        (4200, "INGRES DESCONEGUT U"),
        (5200, "INGRES DESCONEGUT DOS"),
    )
    login_admin(page, live_server.url, treasurer.login)
    url = f"{live_server.url}{reverse('administration:treasury_reconciliation')}"
    page.goto(url)
    review("conciliacio")
    search(page, "Concepte, import, referència o persona", "garcia")
    expect(page.locator("#llistat-resum")).to_have_text("1 línia")
    expect(page.locator("tbody tr")).to_contain_text("Núria García Inventat")
    assert page.url == url

    search(page, "Concepte, import, referència o persona", "desconegut")
    expect(page.locator("#llistat-resum")).to_have_text("2 línies")
    page.keyboard.press("Escape")
    page.locator("h1").click()  # el focus, fora del camp i dels botons
    page.keyboard.press("j")
    expect(page.locator("tr.es-triada")).to_contain_text("DOS")
    page.locator("tr.es-triada").get_by_role("link", name="Casa a mà").click()
    panel = page.locator("[data-panell]")
    expect(panel.get_by_role("heading", name="Casa la línia a mà")).to_be_visible()
    review("conciliacio-cerca-panell")
    page.keyboard.press("k")
    page.keyboard.press("j")
    expect(page.locator("tr.es-triada")).to_contain_text("DESCONEGUT U")

    page.locator(".deposito-comptadors").get_by_role("link", name="proposada").click()
    expect(page).to_have_url(f"{url}?estat=proposed")
    expect(page.locator("#id_estat")).to_have_value("proposed")


def test_mandates_and_remittances(page, live_server, transactional_db, review):
    for number, first in ((311, "Núria"), (502, "Laia")):
        make_member(first, number=number, document=f"0000{number}X")
    treasurer = make_admin("tresoreria.llistats", "treasurer")
    for period, month in (("2026-11", 11), ("2026-12", 12)):
        DirectDebitRemittance.objects.create(
            period=period, collection_date=date(2026, month, 20), item_count=1,
            total_cents=month * 1000, created_by=treasurer,
        )  # fmt: skip
    login_admin(page, live_server.url, treasurer.login)
    url = f"{live_server.url}{reverse('administration:payments_mandates')}"
    page.goto(url)
    search(page, "Soci, número o mandat", "nuria")
    expect(page.locator("#llistat-resum")).to_have_text("1 de 2 socis actius")
    assert page.url == url
    review("mandats-cerca")

    url = f"{live_server.url}{reverse('administration:payments_remittances')}"
    page.goto(url)
    page.locator("#id_period").fill("2027-01")
    search(page, "Període o import", "120")
    expect(page.locator("#llistat-resum")).to_have_text("1 remesa")
    expect(page.locator("tbody tr")).to_contain_text("2026-12")
    # La cerca no toca el que s'havia escrit a «Nova remesa».
    expect(page.locator("#id_period")).to_have_value("2027-01")
    assert page.url == url
    review("remeses-cerca")


def test_enc_132_the_folded_steps_stay_folded(page, live_server, transactional_db, review):
    treasurer = make_admin("tresoreria.llistats", "treasurer")
    lines(treasurer, (4200, "INGRES DESCONEGUT"))
    login_admin(page, live_server.url, treasurer.login)
    page.goto(f"{live_server.url}{reverse('administration:treasury_reconciliation')}")
    steps, title = page.locator("[data-passos]"), page.get_by_text("Com es fa", exact=True)
    expect(steps.get_by_text("La plataforma proposa")).to_be_visible()
    review("conciliacio-passos")
    title.click()
    page.reload()
    expect(steps).not_to_have_attribute("open", "")
    expect(steps.get_by_text("La plataforma proposa")).to_be_hidden()
    assert page.evaluate("localStorage.getItem('cris-passos-conciliacio')") == "1"  # res personal
    review("conciliacio-passos-plegats")
    title.click()
    page.reload()
    expect(steps.get_by_text("La plataforma proposa")).to_be_visible()


def test_enc_132_from_the_member_to_the_mandate(page, live_server, transactional_db, review):
    member = make_member("Núria", number=4102)
    make_member("Biel", number=4103, document="00000003A")
    admin = make_admin("administra.llistats", "administrator")
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:member_detail', args=[member.pk])}")
    review("fitxa-metode")
    page.get_by_role("link", name="Sense resposta").click()
    expect(page.locator("#llistat-resum")).to_have_text("1 de 2 socis actius")
    review("mandats-del-soci")
