"""Butlletí a l'administració (WP6; T-M07-14c) al navegador: el President redacta un esborrany, en
veu la vista prèvia i el nombre de destinataris, tria a quines preferències arriba, l'envia amb la
confirmació i en veu els recomptes. Pantalles a 1280, 390 i 320 px. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import LegalText, Setting
from apps.website import newsletter
from apps.website.models import NewsletterSubscription

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_president_writes_and_sends_a_newsletter(page, live_server, transactional_db, review):
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    text = LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")
    subscription, _ = newsletter.subscribe("subscriptora.inventada@example.org", legal_text=text)
    newsletter.confirm(subscription.token)
    monthly, _ = newsletter.subscribe("resum.inventat@example.org", legal_text=text)
    newsletter.confirm(monthly.token)
    newsletter.set_preference(monthly.token, "Un resum al mes")
    # P-1233 B (decisió 131): el club ha tret una preferència, i algú encara la té.
    old, _ = newsletter.subscribe("antiga.inventada@example.org", legal_text=text)
    newsletter.confirm(old.token)
    old_name = "Només les conferències"
    NewsletterSubscription.objects.filter(pk=old.pk).update(preference=old_name)
    president = make_admin("presidencia.prova", "president")
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_newsletters')}")
    expect(page.get_by_role("heading", name="Butlletí", exact=True)).to_be_visible()
    page.locator("main").get_by_role("link", name="Butlletí nou").click()
    page.get_by_label("Assumpte").fill("Sortides de gener")
    page.get_by_label("Text", exact=True).fill(
        "Primera sortida a les Medes.\n\nInscripcions obertes."
    )
    page.get_by_role("button", name="Desa l'esborrany").click()
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    expect(page.get_by_text("Ara hi ha 3 subscripcions confirmades.")).to_be_visible()
    # P-1073 A (decisió 130): totes marcades; es desmarca «Un resum al mes».
    choices = page.get_by_role("group", name="A qui arriba, segons la preferència que ha triat")
    for box in choices.get_by_role("checkbox").all():
        expect(box).to_be_checked()
    expect(choices.get_by_label(f"{old_name} (1) · preferència antiga")).to_be_checked()
    choices.get_by_label("Un resum al mes (1)").uncheck()
    page.get_by_role("button", name="Envia el butlletí").click()
    expect(page.get_by_role("heading", name="Hi ha 1 error")).to_be_visible()  # Errata
    expect(choices.get_by_label("Un resum al mes (1)")).not_to_be_checked()  # la tria no es perd
    review("butlleti-esborrany")
    page.get_by_label("Confirmo que l'envio ara").check()
    page.get_by_role("button", name="Envia el butlletí").click()
    expect(page.get_by_text("Butlletí a la cua per a 2 destinataris.")).to_be_visible()
    review("butlleti-llista")
    page.locator("main").get_by_role("link", name="Sortides de gener").click()
    expect(page.get_by_text("Destinataris")).to_be_visible()
    expect(page.get_by_text("No s'ha enviat a qui havia triat: Un resum al mes.")).to_be_visible()
    expect(page.locator("main")).not_to_contain_text("@example.org")
    review("butlleti-recomptes")


def test_enc_030_the_administrator_downloads_the_subscribers(
    page, live_server, transactional_db, review, page_checks
):
    """ENC-030 (a, WP7): des de «Butlletí», qui el rep ara i el fitxer CSV."""
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    text = LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")
    for name in ("subscriptora.inventada", "un.altre.correu.inventat.forca.llarg", "pendent"):
        subscription, _ = newsletter.subscribe(f"{name}@example.org", legal_text=text)
        if name != "pendent":
            newsletter.confirm(subscription.token)
    administrator = make_admin("administracio.prova", "administrator")
    login_admin(page, live_server.url, administrator.login)
    page.goto(f"{live_server.url}{reverse('administration:website_newsletters')}")
    page.locator("main").get_by_role("link", name="Subscriptors").click()
    expect(page.get_by_role("heading", name="Subscriptors del butlletí")).to_be_visible()
    expect(page.locator("main")).to_contain_text("subscriptora.inventada@example.org")
    expect(page.locator("main")).not_to_contain_text("pendent@example.org")
    review("subscriptors")
    page_checks.expect_download(reverse("administration:website_subscribers"))
    with page.expect_download() as download:
        page.get_by_role("button", name="Descarrega el CSV").click()
    assert download.value.suggested_filename == "subscriptors-butlleti.csv"
