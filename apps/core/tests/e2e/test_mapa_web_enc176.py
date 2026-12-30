"""ENC-176 (§6.60): el mapa de la web, dibuixat i en taules, i l'avís en retirar una pàgina
enllaçada. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.website import pages
from apps.website.models import MapLayout, Menu, MenuItem, PageDraft
from apps.website.tests.test_blocks_106 import block

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def to(url, label):
    return {"kind": "button", "label": label, "target": url}


@pytest.fixture
def web(transactional_db):
    """Tres pàgines publicades: l'«origen» porta a «desti» i a una adreça que no hi és."""
    president = make_admin("presidencia.prova", "president")
    made = {}
    for slug in ("desti", "altra", "origen"):
        title = f"Pàgina inventada {slug}"
        made[slug] = pages.save_page(None, actor=president, slug=slug, title=title)[0]
    blocks = [to("/desti/", "Cap al destí"), to("/no-hi-es/", "Cap enlloc")]
    pages.save_draft(made["origen"], blocks, president)
    for page in made.values():
        pages.publish_draft(page, president)
    return president, made


def test_the_map_in_tables_and_the_warning_before_retiring(page, live_server, web, review):
    president, made = web
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    page.get_by_role("link", name="Mapa de pàgines").click()
    expect(page.get_by_role("heading", name="Mapa de pàgines")).to_be_visible()
    broken = page.locator('tr[data-estat="missing"]', has_text="Cap enlloc")
    expect(broken).to_contain_text("Enllaç trencat")
    alone = page.locator("tr[data-sola]", has_text="Pàgina inventada altra")
    expect(alone).to_contain_text("Ningú no hi arriba")
    review("mapa-web")

    versions = reverse("administration:website_page_versions", args=[made["desti"].pk])
    page.goto(f"{live_server.url}{versions}")
    expect(page.get_by_text("Si la retires, aquests enllaços")).to_be_visible()
    review("retirar-pagina-enllacada")
    page.get_by_role("button", name="Retira la pàgina").click()
    expect(page.get_by_text("Hi portaven aquests enllaços")).to_contain_text("Cap al destí")


def test_connecting_from_the_table_without_dragging(page, live_server, web, review):
    president, made = web
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_map')}")
    page.get_by_role("button", name="Veu-ho en una taula").click()
    row = page.locator("tr[data-targeta]", has_text="Pàgina inventada altra")
    row.get_by_role("button", name="Afegeix al menú").press("Enter")
    expect(page.get_by_text("«Pàgina inventada altra» és al final del menú.")).to_be_visible()
    # El botó trencat porta ara a una pàgina: queda a l'esborrany, amb el mateix text.
    page.get_by_label("On porta «Cap enlloc»").fill("/altra/")
    page.keyboard.press("Enter")
    expect(page.get_by_text("Publica la pàgina perquè es vegi")).to_be_visible()
    review("mapa-web-connectat")
    assert pages.draft_state(made["origen"])[0][1] == to("/altra/", "Cap enlloc")


def new_page(actor, slug, title, *content):
    made = pages.save_page(None, actor=actor, slug=slug, title=title)[0]
    pages.save_draft(made, list(content), actor)
    pages.publish_draft(made, actor)
    made.refresh_from_db()
    return made


@pytest.fixture
def drawing(transactional_db):
    """«Qui som» (al menú) porta a «Contacte» i a una adreça que no hi és; a «Cursos», ningú."""
    president = make_admin("presidencia.prova", "president")
    MenuItem.objects.filter(parent__isnull=False).delete()
    MenuItem.objects.all().delete()
    contact = new_page(president, "contacte-inventat", "Contacte")
    courses = new_page(president, "cursos-inventats", "Cursos")
    write = block("button", label="Escriu-nos", target="/contacte-inventat/")
    old = block("button", label="Vella", target="/no-hi-es/")
    about = new_page(president, "qui-som-inventat", "Qui som", write, old)
    menu = Menu.objects.get_or_create(code="principal", defaults={"name": "principal"})[0]
    MenuItem.objects.create(menu=menu, label="Qui som", page=about)
    return president, about, contact, courses


def open_map(page, live_server, president):
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_map')}")
    page.get_by_role("button", name="Ajusta").click()


def card(page, web_page):
    return page.locator(f'[data-dibuix="pagina-{web_page.pk}"]')


def drag(page, source, target):
    source.scroll_into_view_if_needed()
    start, end = source.bounding_box(), target.bounding_box()
    page.mouse.move(start["x"] + start["width"] / 2, start["y"] + start["height"] / 2)
    page.mouse.down()
    page.mouse.move(end["x"] + end["width"] / 2, end["y"] + end["height"] / 2, steps=10)
    page.mouse.up()


def test_the_drawing_selects_connects_and_moves(page, live_server, drawing, review):
    president, about, contact, courses = drawing
    page.emulate_media(reduced_motion="reduce")
    open_map(page, live_server, president)
    expect(page.locator("[data-mapa-taules]")).to_be_hidden()
    expect(card(page, courses)).to_contain_text("Ningú no hi arriba")
    review("mapa")

    # Triar una pàgina: només els seus cables, i es diu.
    status, cables = page.locator("[data-mapa-estat]"), page.locator(".mapa-cable")
    expect(cables).to_have_count(3)
    card(page, contact).click()
    expect(status).to_have_text("Es veuen els cables de «Contacte».")
    expect(card(page, contact)).to_have_attribute("aria-pressed", "true")
    expect(cables).to_have_count(1)
    card(page, contact).press("Escape")
    expect(cables).to_have_count(3)
    page.get_by_role("button", name="1 enllaç trencat").click()
    expect(cables).to_have_count(1)
    page.get_by_role("button", name="1 enllaç trencat").click()

    # Moure amb el teclat i amb el ratolí: queda desat per a aquest compte.
    with page.expect_response(lambda r: r.url.endswith("/mapa/targeta/")) as saved:
        card(page, courses).press("ArrowDown")
    assert saved.value.status == 204
    # Dues targetes seguides: es desen totes dues.
    card(page, contact).press("ArrowDown")
    card(page, about).press("ArrowDown")
    page.wait_for_timeout(1500)  # 400 ms d'espera i la petició
    kept = MapLayout.objects.get(account=president).positions
    assert {f"pagina-{contact.pk}", f"pagina-{about.pk}"} <= set(kept)
    box = card(page, courses).bounding_box()
    with page.expect_response(lambda r: r.url.endswith("/mapa/targeta/")) as saved:
        page.mouse.move(box["x"] + 20, box["y"] + 20)
        page.mouse.down()
        page.mouse.move(box["x"] + 20, box["y"] + 60, steps=5)
        page.mouse.up()
    assert saved.value.status == 204
    assert MapLayout.objects.get(account=president).positions[f"pagina-{courses.pk}"]

    # El botó «Escriu-nos», estirat fins a «Cursos»: canvia l'esborrany i el cable es veu.
    ports = card(page, about).locator(".mapa-port.es-estira")
    expect(ports).to_have_count(2)
    drag(page, ports.first, card(page, courses))
    expect(page.get_by_text("porta a «Cursos»")).to_be_visible()
    assert PageDraft.objects.get(page=about).blocks[0]["target"] == "/cursos-inventats/"
    expect(page.locator(".mapa-cable.es-nou")).to_have_css("animation-duration", "0s")

    # El menú, estirat fins a «Contacte»: s'hi afegeix.
    page.get_by_role("button", name="Ajusta").click()
    drag(page, page.locator('[data-dibuix="principal"] .mapa-port.es-estira'), card(page, contact))
    expect(page.get_by_text("és al final del menú")).to_be_visible()
    assert MenuItem.objects.filter(page=contact).exists()


def test_the_table_is_one_click_away_and_alone_on_a_phone(page, live_server, drawing, review):
    open_map(page, live_server, drawing[0])
    tables, sketch = page.locator("[data-mapa-taules]"), page.locator("[data-mapa]")
    page.get_by_role("button", name="Veu-ho en una taula").click()
    expect(tables).to_be_visible()
    expect(sketch).to_be_hidden()
    page.get_by_role("button", name="Veu el dibuix").click()
    expect(sketch).to_be_visible()

    # En pantalla estreta, la taula i cap botó de canviar de vista.
    page.set_viewport_size({"width": 390, "height": 844})
    expect(tables).to_be_visible()
    expect(sketch).to_be_hidden()
    expect(page.get_by_role("button", name="Veu-ho en una taula")).to_be_hidden()
    review("mapa-estret")
