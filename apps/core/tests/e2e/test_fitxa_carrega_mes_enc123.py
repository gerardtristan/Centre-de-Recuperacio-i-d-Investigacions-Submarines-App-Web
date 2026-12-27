"""ENC-123 (decisió 134, lot A): «Carrega'n més» a les seccions de la fitxa del soci, al navegador.
No perd el focus ni el que s'escriu en un formulari, un error deixa les files que hi havia i, sense
JavaScript, tot funciona. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import business_settings, consents
from apps.core.models import Consent
from apps.members import settings as values

from .conftest import login_admin, make_admin
from .test_fitxa_seccions_enc123 import full_file, rows  # noqa: F401 (fixture)

pytestmark = pytest.mark.e2e


def more(page):
    return page.get_by_role("link", name="Carrega'n")


def test_more_rows_with_the_keyboard(page, live_server, full_file, review):  # noqa: F811
    admin = make_admin("fitxa.seccions", "secretary", "treasurer")
    total = full_file.fees.count()
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:member_detail', args=[full_file.pk])}")
    page.locator("#quotes > summary").focus()
    page.keyboard.press("Enter")
    expect(rows(page)).to_have_count(5)
    expect(page.locator("#quotes .seccio-mes")).to_contain_text(f"5 de {total}")
    review("fitxa-quotes-oberta")
    more(page).focus()
    page.keyboard.press("Enter")
    expect(rows(page)).to_have_count(total)
    expect(more(page)).to_have_count(0)
    expect(page.locator("#quotes-mes")).to_be_focused()  # el focus no torna a dalt de tot
    review("fitxa-quotes-totes")


def test_the_same_without_javascript(page, live_server, full_file):  # noqa: F811
    login_admin(page, live_server.url, make_admin("tresoreria.seccions", "treasurer").login)
    context = page.context.browser.new_context(
        java_script_enabled=False, storage_state=page.context.storage_state()
    )
    plain = context.new_page()
    detail = reverse("administration:member_detail", args=[full_file.pk])
    plain.goto(f"{live_server.url}{detail}")
    plain.locator("#quotes > summary").click()
    expect(rows(plain)).to_have_count(5, timeout=15_000)
    more(plain).click()
    expect(rows(plain)).to_have_count(full_file.fees.count(), timeout=15_000)
    assert plain.url.endswith(f"{detail}?obre=quotes&files=10#quotes")
    context.close()


def test_an_error_keeps_the_rows_and_can_be_tried_again(page, live_server, full_file, page_checks):  # noqa: F811
    login_admin(page, live_server.url, make_admin("tresoreria.seccions", "treasurer").login)
    detail = reverse("administration:member_detail", args=[full_file.pk])
    page.goto(f"{live_server.url}{detail}?obre=quotes")
    path = reverse("administration:member_section", args=[full_file.pk, "quotes"])
    page_checks.expect(500, path)
    page_checks.ignore("Response Status Error Code 500")  # el missatge de l'HTMX a la consola
    page.route(f"**{path}*", lambda route: route.fulfill(status=500, body=""))
    more(page).click()
    error = page.get_by_role("alert").filter(has_text="No n'hem pogut carregar més.")
    expect(error).to_be_visible()
    expect(rows(page)).to_have_count(5)
    page.unroute(f"**{path}*")
    more(page).click()
    expect(rows(page)).to_have_count(full_file.fees.count())
    expect(error).to_have_count(0)


def test_loading_more_keeps_what_is_being_written(page, live_server, texts, member, secretary):
    admin = make_admin("ajustos.seccions", "administrator")
    business_settings.change(values.DETAIL_ROWS, 1, admin)
    images = consents.publish_text("images", "Text inventat: ús d'imatges.", by=texts)
    letter = consents.publish_text("newsletter", "Text inventat: butlletí.", by=texts)
    for text in (images, letter):
        consents.grant_accepted(member.person, text, channel=Consent.Channel.WEB)
    login_admin(page, live_server.url, secretary.login)
    detail = reverse("administration:member_detail", args=[member.pk])
    page.goto(f"{live_server.url}{detail}?obre=consentiments")
    page.locator("summary", has_text="Retira el consentiment d'imatges").click()
    page.get_by_label("Motiu de la retirada").fill("Ho demana per correu (inventat).")
    before = rows(page, "consentiments").count()
    page.locator("#consentiments-mes").click()
    expect(rows(page, "consentiments")).to_have_count(before + 1)
    expect(page.get_by_label("Motiu de la retirada")).to_have_value(
        "Ho demana per correu (inventat)."
    )
