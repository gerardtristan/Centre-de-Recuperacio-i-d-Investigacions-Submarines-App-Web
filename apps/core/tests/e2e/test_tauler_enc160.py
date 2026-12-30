"""ENC-160 (§6.54): el tauler per afegir blocs. El bloc surt on s'ha clicat («+», «/» o el botó),
el cercador accepta sinònims i només s'ofereix el que la pàgina admet. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.website import pages
from apps.website.models import PageDraft

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def kinds_of(web):
    return [block["kind"] for block in PageDraft.objects.get(page=web).blocks]


def test_add_blocks_where_you_click(page, live_server, transactional_db, review, page_checks):
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="tauler-inventat", title="Tauler")[0]
    pages.save_draft(
        web,
        [
            {"kind": "heading", "text": "Sortides inventades", "level": 2},
            {"kind": "text", "body": "Sortim cada diumenge."},
        ],
        president,
    )
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    preview = page.frame_locator("[data-vista-previa]")
    panel = page.get_by_role("dialog", name="Afegeix un bloc")
    saved = page.get_by_text("Esborrany desat.")

    # «+» al peu del primer bloc: el nou va entre tots dos. «imatge» també troba les fotos.
    preview.locator('[data-bloc="0"] > .editor-mes:not(.es-abans)').click()
    expect(panel).to_be_visible()
    search = panel.get_by_role("searchbox")
    expect(search).to_be_focused()
    search.fill("imatge")
    expect(panel.get_by_role("button", name="Galeria", exact=True)).to_be_visible()
    expect(panel.get_by_role("button", name="Botó", exact=True)).to_be_hidden()
    search.fill("cap cosa així")
    expect(panel.get_by_text("Cap bloc no hi coincideix.")).to_be_visible()
    search.fill("")
    review("tauler")
    panel.get_by_role("button", name="Separador", exact=True).click()
    expect(saved).to_be_visible()
    expect(panel).to_be_hidden()
    assert kinds_of(web) == ["heading", "divider", "text"]

    # «+» de dalt, amb el teclat: davant de tot. Enter al cercador afegeix el primer resultat.
    preview.locator(".editor-mes.es-abans").press("Enter")
    search.fill("espai")
    search.press("Enter")
    expect(preview.locator("[data-bloc]")).to_have_count(4)
    assert kinds_of(web) == ["spacer", "heading", "divider", "text"]

    # «/» en una línia buida d'un text: el bloc nou va després d'aquell text.
    preview.get_by_text("Sortim cada diumenge.").click()  # es tria el text i s'hi pot escriure
    expect(preview.locator('[data-bloc="3"] [role="textbox"]').first).to_be_focused()
    page.keyboard.press("Control+End")
    page.keyboard.press("Enter")
    page.keyboard.type("/")
    expect(panel).to_be_visible()
    panel.get_by_role("button", name="Tres targetes").click()
    expect(preview.locator("[data-bloc]")).to_have_count(5)
    assert kinds_of(web) == ["spacer", "heading", "divider", "text", "project_cards"]
    assert PageDraft.objects.get(page=web).blocks[3]["body"].strip() == "Sortim cada diumenge."

    # El botó de la columna afegeix després del bloc triat; Esc tanca sense fer res.
    page.get_by_role("button", name="Afegeix un bloc", exact=True).press("Enter")
    expect(panel).to_be_visible()
    page.keyboard.press("Escape")
    expect(panel).to_be_hidden()
    assert len(kinds_of(web)) == 5
    review("tauler-blocs")
