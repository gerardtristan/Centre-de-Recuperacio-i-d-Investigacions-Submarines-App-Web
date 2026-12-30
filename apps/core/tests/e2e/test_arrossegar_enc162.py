"""ENC-162 (§6.58): columnes i arrossegar. Un bloc entra a una columna amb el «+», un altre
s'hi arrossega, es canvia de columna amb «Mou a» i el teclat, i es canvia el nombre de columnes.
Al mòbil les columnes s'apilen en l'ordre de lectura. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.website import pages
from apps.website.models import PageDraft

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def draft_of(web):
    return PageDraft.objects.get(page=web).blocks


def words(column):
    return [block.get("text", block["kind"]) for block in column]


def drag(block, onto):
    """Per la nansa, a poc a poc, com una mà: amb un sol salt no arriben tots els «dragover»."""
    mouse = block.page.mouse
    onto.scroll_into_view_if_needed()
    block.hover()
    block.locator("> .editor-agafa").hover()
    mouse.down()
    start = block.locator("> .editor-agafa").bounding_box()
    mouse.move(start["x"] + 20, start["y"] + 20, steps=4)
    block.page.wait_for_timeout(200)  # Sortable comença l'arrossegament al torn següent
    box = onto.bounding_box()
    mouse.move(box["x"] + 40, box["y"] + box["height"] / 2, steps=20)
    block.page.wait_for_timeout(200)  # el moviment dels veïns
    mouse.move(box["x"] + 44, box["y"] + box["height"] / 2 + 2, steps=4)
    block.page.wait_for_timeout(200)
    with block.page.expect_response(lambda r: r.request.method == "POST"):
        mouse.up()  # no es llegeix la base de dades fins que el servidor ha contestat


def test_blocks_are_dropped_into_columns(page, live_server, transactional_db, review, page_checks):
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="columnes-inventades", title="Columnes")[0]
    pages.save_draft(
        web,
        [
            {"kind": "heading", "text": "Sortides", "level": 2},
            {
                "kind": "section",
                "columns": [[{"kind": "heading", "text": "Esquerra", "level": 3}], []],
            },
            {"kind": "heading", "text": "Darrera", "level": 2},
        ],
        president,
    )
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    preview = page.frame_locator("[data-vista-previa]")
    saved = page.get_by_text("Esborrany desat.").first

    # El «+» d'una columna buida: el tauler no ofereix una altra secció.
    preview.locator('.bloc-columna[data-columna="1"] .editor-mes').click()
    panel = page.get_by_role("dialog", name="Afegeix un bloc")
    expect(panel.get_by_role("button", name="Separador", exact=True)).to_be_visible()
    expect(panel.get_by_role("button", name="Secció", exact=True)).to_be_hidden()
    panel.get_by_role("button", name="Separador", exact=True).click()
    expect(saved).to_be_visible()
    expect(preview.locator('.bloc-columna[data-columna="1"] [data-dins]')).to_have_count(1)
    assert words(draft_of(web)[1]["columns"][1]) == ["divider"]

    # Arrossegar el darrer títol per la nansa fins a la segona columna, sota el separador.
    darrera = preview.locator('[data-blocs] > [data-bloc="2"]')
    darrera.hover()
    drag(darrera, preview.locator('.bloc-columna[data-columna="1"] [data-dins]').last)
    expect(page.locator('[data-tros="missatges"]')).to_contain_text("Darrera")
    expect(preview.locator("[data-blocs] > [data-bloc]")).to_have_count(2)
    assert sorted(words(draft_of(web)[1]["columns"][1])) == ["Darrera", "divider"]
    expect(page.locator("[data-editor-blocs] li[data-niat]")).to_have_count(3)
    review("columnes")

    def pick(name):
        with page.expect_response(lambda r: "bloc=" in r.url):
            page.locator("[data-editor-blocs] a", has_text=name).press("Enter")
        page.wait_for_load_state("networkidle")  # amb una acció en curs, la següent no s'envia

    # D'una columna a l'altra sense arrossegar: «Mou a», amb el teclat.
    pick("Esquerra")
    page.get_by_label("Mou a").select_option("1.1.-1")
    page.get_by_role("button", name="Mou-lo").press("Enter")
    expect(page.locator('[data-tros="missatges"]')).to_contain_text("Esquerra")
    assert words(draft_of(web)[1]["columns"][0]) == []

    # I tornar-hi arrossegant: de la segona columna a la primera, que és buida.
    esquerra = preview.locator('.bloc-columna[data-columna="1"] [data-dins]', has_text="Esquerra")
    esquerra.hover()
    drag(esquerra, preview.locator('.bloc-columna[data-columna="0"] .editor-mes-buit'))
    expect(preview.locator('.bloc-columna[data-columna="0"] [data-dins]')).to_have_count(1)
    assert words(draft_of(web)[1]["columns"][0]) == ["Esquerra"]

    # Sense arrossegar: des de la llista, «Mou a» el torna a dalt de la pàgina.
    pick("Darrera")
    target = page.get_by_label("Mou a")
    expect(target).to_be_visible()
    target.select_option("-1")
    page.get_by_role("button", name="Mou-lo").press("Enter")
    expect(page.locator("[data-editor-blocs] li:not([data-niat])")).to_have_count(3)
    assert words(draft_of(web)) == ["Darrera", "Sortides", "section"]

    # El nombre de columnes: en treure'n una, els blocs passen a la que queda.
    page.locator("[data-editor-blocs] li:not([data-niat]) a", has_text="Secció").press("Enter")
    one = page.locator("#editor-columnes-1")
    expect(page.locator("#editor-columnes-2")).to_have_attribute("aria-pressed", "true")
    one.press("Enter")
    expect(page.locator("#editor-columnes-1")).to_have_attribute("aria-pressed", "true")
    expect(preview.locator(".bloc-columna")).to_have_count(1)
    assert words(draft_of(web)[2]["columns"][0]) == ["Esquerra", "divider"]

    # Fer columnes: una secció nova, des del tauler i només amb el teclat.
    page.get_by_role("button", name="Afegeix un bloc", exact=True).press("Enter")
    panel.get_by_role("searchbox").fill("columnes")
    panel.get_by_role("button", name="Secció", exact=True).press("Enter")
    expect(page.locator("#editor-columnes-2")).to_have_attribute("aria-pressed", "true")
    expect(preview.locator(".bloc-columnes-2")).to_have_count(1)


def test_on_a_phone_the_columns_stack_in_reading_order(page, live_server, transactional_db, review):
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="columnes-mobil", title="Columnes")[0]
    pages.save_draft(
        web,
        [
            {
                "kind": "section",
                "columns": [
                    [{"kind": "heading", "text": "Primera", "level": 2}],
                    [{"kind": "heading", "text": "Segona", "level": 2}],
                ],
            }
        ],
        president,
    )
    login_admin(page, live_server.url, president.login)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    preview = page.frame_locator("[data-vista-previa]")
    first = preview.get_by_role("heading", name="Primera").bounding_box()
    second = preview.get_by_role("heading", name="Segona").bounding_box()
    assert second["y"] >= first["y"] + first["height"]
    assert abs(second["x"] - first["x"]) < 2
    review("columnes-mobil")
