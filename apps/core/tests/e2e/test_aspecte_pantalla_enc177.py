"""ENC-177 (§6.55): el panell d'aspecte, el regle d'amplada i les miniatures de plantilla, amb
el teclat. L'aspecte es veu a la vista prèvia, es desa i «Desfés» el torna. Dades inventades."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.website import pages
from apps.website.models import Page, PageDraft

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def wait_look(page, web, name, value):
    """El desat de l'aspecte arriba al cap d'un moment."""
    for _ in range(200):
        if PageDraft.objects.get(page=web).look.get(name) == value:
            return
        page.wait_for_timeout(100)
    assert PageDraft.objects.get(page=web).look.get(name) == value


def test_look_width_and_templates(page, live_server, transactional_db, review):
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="aspecte-inventat", title="Aspecte")[0]
    block = {"kind": "heading", "text": "Sortides inventades", "level": 2}
    pages.save_draft(web, [block], president)
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    article = page.frame_locator("[data-vista-previa]").locator("[data-blocs]")
    panel = page.get_by_role("region", name="Aspecte de la pàgina")

    # Amb el teclat: les fletxes canvien la lletra; es veu i es desa.
    panel.get_by_role("radio", name="Club").focus()
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowRight")
    expect(article).to_have_class(re.compile(r"pagina-lletra-bitacola"))
    wait_look(page, web, "font_pair", "bitacola")
    expect(panel.get_by_role("radio", name="Bitàcola")).to_be_checked()
    panel.get_by_text("Rectes").click()
    expect(article).to_have_class(re.compile(r"pagina-cantons-square"))
    wait_look(page, web, "corners", "square")
    review("aspecte")

    # «Desfés» torna les cantonades i la vista prèvia també.
    page.get_by_role("button", name="Desfés").click()
    expect(article).to_have_class(re.compile(r"pagina-cantons-round"))
    expect(panel.get_by_role("radio", name="Rodones")).to_be_checked()

    # El regle: amb les fletxes, de 10 en 10 px, i diu on canvia la composició.
    ruler = page.get_by_role("slider", name="Amplada")
    ruler.focus()
    expect(ruler).to_have_value("390")
    page.keyboard.press("PageUp")
    page.keyboard.press("PageUp")
    page.keyboard.press("ArrowRight")
    expect(ruler).to_have_attribute("aria-valuetext", "600 px · tauleta")
    frame = page.locator("[data-vista-previa]")
    expect(frame).to_have_css("width", "600px")


def test_a_template_is_chosen_from_its_miniature(page, live_server, transactional_db, review):
    president = make_admin("presidencia.prova", "president")
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    expect(page.get_by_role("group", name="Plantilla").get_by_role("radio")).to_have_count(
        len(Page.Template.values)
    )
    miniature = page.frame_locator('iframe[title="Miniatura: Portada"]')
    expect(miniature.get_by_role("heading").first).to_be_visible()
    page.get_by_role("button", name=re.compile(r"Mostra-la en gran\s*: Secció")).press("Enter")
    dialog = page.get_by_role("dialog", name="Secció")
    expect(dialog.frame_locator("iframe").get_by_role("heading").first).to_be_visible()
    review("plantilla-gran")
    dialog.get_by_role("button", name="Tria aquesta plantilla").click()
    expect(page.get_by_role("radio", name="Secció")).to_be_checked()
    review("plantilles")
