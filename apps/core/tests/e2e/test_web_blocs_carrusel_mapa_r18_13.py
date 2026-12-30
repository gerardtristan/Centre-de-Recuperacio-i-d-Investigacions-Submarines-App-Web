"""Blocs «Carrusel d'imatges» i «Mapa» de la web (R18-13, P-1109, RN-M07-27, decisió 126), al
navegador: l'editor els ofereix, els desa amb l'adreça validada, la vista prèvia canvia l'amplada
amb el commutador de dispositiu; la pàgina pública els pinta sense tercers, el carrusel es mou amb
els botons, els punts i el teclat, no avança sol i, sense JavaScript, són fotos una sota l'altra.
Fotos del club de `static/img/web` (decisió 107). Pantalles a 1280, 390 i 320 px. Només dades
inventades."""

import pytest
from django.conf import settings
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Setting
from apps.website import media, pages
from apps.website.models import PageDraft

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
MAP_URL = "https://mapes.exemple.cat/local-del-club"
FOLDER = settings.BASE_DIR / "static" / "img" / "web"
LICENCE = "Galeria de fotos del club; permís d'imatge (decisió 107)"
PHOTOS = (
    ("fauna-estrella-de-mar-vermella.jpg", "Una estrella de mar vermella"),
    ("fauna-nudibranqui-lila.jpg", "Un nudibranqui lila"),
    ("fauna-anemona-groga.jpg", "Una anèmona groga"),
    ("fauna-sarg-i-roca.jpg", "Un sarg davant d'una roca"),
)


def _keys(president):
    Setting.objects.filter(key="website.public_images_enabled").update(initial_value=True)
    return [
        str(media.store_image((FOLDER / name).read_bytes(), actor=president, alt_text=alt,
                              shows_people=False, author=media.unknown_author(),
                              licence_note=LICENCE).key)
        for name, alt in PHOTOS
    ]  # fmt: skip


def _page(president, slug="carrusel-i-mapa"):
    keys = _keys(president)
    web = pages.save_page(None, actor=president, slug=slug, title="Carrusel i mapa")[0]
    blocks = [
        {"kind": "heading", "text": "Fauna i local", "level": 2},
        {"kind": "carousel", "media": keys, "caption": "Fauna del fons marí"},
        {"kind": "map", "media": keys[3], "url": MAP_URL, "caption": "El local del club",
         "width": "wide"},
    ]  # fmt: skip
    return web, blocks, keys


def _loaded(page):
    # Les fotos són `loading="lazy"` i les diapositives queden fora de la pista visible: amb la
    # màquina carregada el navegador trigava a demanar-les (T-DX-330). Aquí no es prova la càrrega
    # mandrosa, només que es veuen: es demanen totes de seguida.
    page.evaluate(
        "() => document.querySelectorAll('figure img').forEach(i => { i.loading = 'eager'; })"
    )
    for img in page.locator("figure img").all():
        page.wait_for_function("i => i.complete && i.naturalWidth > 0", arg=img.element_handle())


def _current(page):
    return page.locator('[data-carrusel-punt][aria-current="true"]')


def test_the_public_carousel_moves_without_autoplay_and_the_map_is_a_safe_link(
    page, live_server, transactional_db, review
):
    president = make_admin("presidencia.prova", "president")
    web, blocks, _keys_ = _page(president)
    pages.publish_page(web, blocks, president)
    hosts = []
    page.on("request", lambda request: hosts.append(request.url.split("/")[2]))
    page.goto(f"{live_server.url}/carrusel-i-mapa/")
    _loaded(page)

    controls = page.locator("[data-carrusel-controls]")
    expect(controls).to_be_visible()  # amb JavaScript, els controls surten
    expect(_current(page)).to_have_attribute("data-text", "Imatge 1 de 4")
    review("web-carrusel-i-mapa-public")

    # Mai avança sol (RN-M07-27, D20): res no canvia sense que ningú no premi res.
    page.wait_for_timeout(1500)
    expect(_current(page)).to_have_attribute("data-text", "Imatge 1 de 4")

    track = page.locator("[data-carrusel-pista]")
    page.get_by_role("button", name="Imatge següent").click()
    expect(_current(page)).to_have_attribute("data-text", "Imatge 2 de 4")
    page.wait_for_function(
        "t => Math.abs(t.scrollLeft - t.clientWidth) < 2", arg=track.element_handle()
    )
    page.get_by_role("button", name="Imatge següent").click()  # dues seguides, sense esperar
    page.get_by_role("button", name="Imatge següent").click()
    expect(_current(page)).to_have_attribute("data-text", "Imatge 4 de 4")
    page.wait_for_function(
        "t => Math.abs(t.scrollLeft - 3 * t.clientWidth) < 2", arg=track.element_handle()
    )
    page.get_by_role("button", name="Mostra la imatge 1 de 4").click()
    page.wait_for_function("t => t.scrollLeft < 2", arg=track.element_handle())
    page.get_by_role("button", name="Mostra la imatge 4 de 4").click()
    expect(_current(page)).to_have_attribute("data-text", "Imatge 4 de 4")
    page.get_by_role("button", name="Imatge següent").click()  # dona la volta
    expect(_current(page)).to_have_attribute("data-text", "Imatge 1 de 4")
    page.wait_for_function("t => t.scrollLeft < 2", arg=track.element_handle())
    page.get_by_role("button", name="Imatge anterior").click()
    expect(_current(page)).to_have_attribute("data-text", "Imatge 4 de 4")
    page.wait_for_function(
        "t => Math.abs(t.scrollLeft - 3 * t.clientWidth) < 2", arg=track.element_handle()
    )

    # El teclat: la pista s'enfoca i les fletxes la mouen.
    track.focus()
    page.keyboard.press("ArrowRight")
    expect(_current(page)).to_have_attribute("data-text", "Imatge 1 de 4")
    page.keyboard.press("ArrowRight")
    expect(_current(page)).to_have_attribute("data-text", "Imatge 2 de 4")
    page.keyboard.press("ArrowLeft")
    expect(_current(page)).to_have_attribute("data-text", "Imatge 1 de 4")
    expect(page.locator("[data-carrusel-estat]")).to_have_text("Imatge 1 de 4", timeout=3000)

    # El mapa: una imatge estàtica amb un enllaç; cap iframe, cap script de tercers.
    link = page.locator("a.bloc-mapa-enllac")
    expect(link).to_have_attribute("href", MAP_URL)
    expect(link).to_have_attribute("target", "_blank")
    expect(link).to_have_attribute("rel", "noopener noreferrer")
    expect(link.get_by_role("img")).to_have_attribute("alt", "Un sarg davant d'una roca")
    expect(link).to_contain_text("Obre el mapa")
    expect(page.locator("iframe")).to_have_count(0)
    assert set(hosts) == {live_server.url.split("/")[2]}  # res fora del servidor propi


def test_a_late_scrollend_does_not_undo_the_move_in_progress(page, live_server, transactional_db):
    """T-DX-330: un `scrollend` d'un desplaçament anterior (la volta, instantània) pot arribar
    quan ja corre el suau a la foto següent; no ha de donar el moviment per acabat ni tornar a
    marcar la foto de partida: la fletxa esquerra següent s'ha d'interpretar des de la foto de
    destí. Es reprodueix de manera determinista amb l'esdeveniment disparat a mà, en una tasca."""
    president = make_admin("presidencia.prova", "president")
    web, blocks, _keys_ = _page(president)
    pages.publish_page(web, blocks, president)
    page.goto(f"{live_server.url}/carrusel-i-mapa/")
    _loaded(page)
    shown = page.evaluate(
        """() => {
            const track = document.querySelector("[data-carrusel-pista]");
            document.querySelector("[data-carrusel-seguent]").click(); // suau: 1 -> 2
            track.dispatchEvent(new Event("scrollend")); // l'endarrerit d'abans
            track.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowLeft", bubbles: true }));
            const point = '[data-carrusel-punt][aria-current="true"]';
            return document.querySelector(point).dataset.text;
        }"""
    )
    assert shown == "Imatge 1 de 4"  # de la 2 a la 1; sense l'arreglo, de la 1 a la 4


def test_prefers_reduced_motion_moves_the_carousel_at_once(
    page, live_server, transactional_db, review
):
    president = make_admin("presidencia.prova", "president")
    web, blocks, _keys_ = _page(president)
    pages.publish_page(web, blocks, president)
    page.emulate_media(reduced_motion="reduce")
    page.goto(f"{live_server.url}/carrusel-i-mapa/")
    _loaded(page)
    track = page.locator("[data-carrusel-pista]")
    page.get_by_role("button", name="Imatge següent").click()
    # Sense moviment suau: arriba a la segona foto de seguida.
    page.wait_for_function(
        "t => Math.abs(t.scrollLeft - t.clientWidth) < 2", arg=track.element_handle(), timeout=400
    )
    expect(_current(page)).to_have_attribute("data-text", "Imatge 2 de 4")


def test_without_javascript_the_carousel_is_a_list_of_photos_one_under_the_other(
    page, live_server, transactional_db
):
    president = make_admin("presidencia.prova", "president")
    web, blocks, _keys_ = _page(president)
    pages.publish_page(web, blocks, president)
    context = page.context.browser.new_context(java_script_enabled=False)
    try:
        plain = context.new_page()
        plain.goto(f"{live_server.url}/carrusel-i-mapa/")
        expect(plain.locator("[data-carrusel-controls]")).to_be_hidden()
        photos = plain.locator(".bloc-carrusel-pista img")
        expect(photos).to_have_count(4)
        boxes = [photos.nth(i).bounding_box() for i in range(4)]
        tops = [box["y"] for box in boxes]
        assert tops == sorted(tops) and len(set(tops)) == 4  # una sota l'altra
        assert len({round(box["x"]) for box in boxes}) == 1
        expect(plain.locator("a.bloc-mapa-enllac")).to_have_attribute("href", MAP_URL)
    finally:
        context.close()


def test_the_editor_offers_both_blocks_validates_the_link_and_the_preview_switches_size(
    page, live_server, transactional_db, review, page_checks
):
    president = make_admin("presidencia.prova", "president")
    web, blocks, keys = _page(president, "editor-carrusel-i-mapa")
    pages.save_draft(web, [{"kind": "map"}, {"kind": "carousel"}], president)
    login_admin(page, live_server.url, president.login)
    editor = f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}"
    page.goto(editor)
    photos = page.locator("[data-tauler] fieldset", has=page.locator("legend", has_text="Fotos"))
    names = {name.strip() for name in photos.locator("button").all_text_contents()}
    assert names >= {"Carrusel d'imatges", "Mapa"}

    page.goto(f"{editor}?bloc=0")
    expect(page.get_by_role("heading", name="Mapa", exact=True)).to_be_visible()
    page.locator("label.fototeca-foto", has_text="Un sarg davant d'una roca").click()
    page.get_by_label("Pàgina del mapa").fill("javascript:alert(1)")
    action = reverse("administration:website_page_editor_action", args=[web.pk])
    page_checks.expect(400, action)  # el formulari amb l'error
    page.get_by_role("button", name="Desa el bloc").click()
    # L'error del formulari, no l'avís del revisor, que ja hi era: la resposta arriba sense
    # recarregar (ENC-158) i el que s'escrigui abans es perdria amb el formulari que torna.
    expect(page.get_by_role("alert").get_by_text("no és com el seu tipus demana")).to_be_visible()
    assert PageDraft.objects.get(page=web).blocks[0] == {"kind": "map"}  # res no s'ha desat
    page.get_by_label("Pàgina del mapa").fill(MAP_URL)
    page.get_by_role("button", name="Desa el bloc").click()
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    saved = PageDraft.objects.get(page=web).blocks[0]
    assert saved["url"] == MAP_URL and saved["media"] == keys[3]

    page.goto(f"{editor}?bloc=1")
    expect(page.get_by_role("heading", name="Carrusel d'imatges", exact=True)).to_be_visible()
    for _name, alt in PHOTOS[:3]:
        page.locator("label.fototeca-foto", has_text=alt).click()
    page.get_by_role("button", name="Desa el bloc").click()
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    assert sorted(PageDraft.objects.get(page=web).blocks[1]["media"]) == sorted(keys[:3])

    # La vista prèvia pinta els dos blocs i el commutador només en canvia l'amplada.
    preview = page.frame_locator("[data-vista-previa]")
    expect(preview.locator("figure.bloc-carousel")).to_be_visible()
    # El bloc desat porta un guió: la vista prèvia es torna a carregar i el carrusel hi funciona.
    expect(preview.locator("[data-carrusel-controls]")).to_be_visible()
    expect(preview.locator("a.bloc-mapa-enllac")).to_be_visible()
    expect(preview.locator("iframe")).to_have_count(0)
    view = page.locator("[data-probador-vista]")
    for label, width in (("Mòbil", "390px"), ("Tauleta", "768px"), ("Escriptori", "1280px")):
        page.locator("[data-probador-dispositius] label", has_text=label).click()
        page.wait_for_function(
            "([e, w]) => e.style.getPropertyValue('--probador-amplada') === w",
            arg=[view.element_handle(), width],
        )
    for img in preview.locator("figure img").all():
        page.wait_for_function("i => i.complete && i.naturalWidth > 0", arg=img.element_handle())
    review("editor-carrusel-i-mapa")
