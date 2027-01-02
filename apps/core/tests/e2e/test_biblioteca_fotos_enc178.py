"""La biblioteca de fotos al navegador (ENC-178; RN-M07-29): pujar, canviar i retirar una foto;
moure'n i desfer-ho; «Fes-la servir»; i els gestos de la §6.61 (rectangle, Maj, «Selecciona» i
arrossegar a una carpeta). A 1280, 390 i 320 px. Dades i imatges inventades."""

import io
import re

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from playwright.sync_api import expect

from apps.activities.models import Activity
from apps.activities.tests.helpers import an_outing
from apps.core.models import Setting
from apps.website import media, news, pages, render
from apps.website.models import MediaAsset, MediaFolder

from .conftest import login_admin, make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def picture(colour) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (640, 480), colour).save(out, "JPEG")
    return out.getvalue()


@pytest.fixture
def admin(page, live_server, transactional_db):
    account = make_admin("comunicacio.fotos", "administrator")
    login_admin(page, live_server.url, account.login)
    return account


@pytest.fixture
def shot(page, review):
    """La captura, quan les fotos ja s'han carregat."""

    def take(name):
        page.evaluate("for (const i of document.images) i.loading = 'eager'")
        page.wait_for_function("[...document.images].every(i => i.complete && i.naturalWidth)")
        review(name)

    return take


def opened(page, live_server, name="website_library", *args):
    page.goto(live_server.url + reverse(f"administration:{name}", args=args))


def photo(admin, alt_text, colour, **details):
    data = {"author": "Autora Inventada", "licence_note": "Cedida al club", **details}
    return media.store_image(picture(colour), actor=admin, alt_text=alt_text,
                             shows_people=data.pop("shows_people", False), **data)  # fmt: skip


def test_upload_find_change_and_retire_a_photo(page, live_server, admin, shot, page_checks):
    opened(page, live_server)
    expect(page.get_by_text("Encara no hi ha cap foto.")).to_be_visible()
    page.get_by_role("link", name="Carpeta nova").click()
    page.get_by_label("Nom de la carpeta").fill("Medes 2026")
    shot("carpeta-nova")
    page.get_by_role("button", name="Desa la carpeta").click()
    page.get_by_role("link", name="Puja una foto").click()
    shot("puja-una-foto")
    page.get_by_label("Foto", exact=True).set_input_files(
        {"name": "barca.jpg", "mimeType": "image/jpeg", "buffer": picture((20, 90, 140))}
    )
    page.get_by_label("Text alternatiu").fill("Una barca blava")
    page.get_by_role("group", name="S'hi veuen persones?").get_by_label("No").check()
    page.get_by_label("Carpeta").select_option(label="Medes 2026")
    page.get_by_label("Etiquetes").fill("estiu, barca")
    page.get_by_role("button", name="Desa la foto").click()
    expect(page.get_by_text("Foto desada a la biblioteca.")).to_be_visible()
    expect(page.get_by_text("No es pot publicar")).to_be_visible()  # hi falta el permís d'ús
    page.get_by_label("Permís d'ús").fill("Cedida al club")
    page.get_by_role("button", name="Desa", exact=True).click()
    expect(page.locator(".estat-ok")).to_have_text("✓ Es pot publicar")
    found = pages.save_page(None, actor=admin, slug="inventada", title="Pàgina inventada")[0]
    pages.save_draft(found, [{"kind": "image", "media": str(MediaAsset.objects.get().key)}], admin)
    page.reload()
    expect(page.get_by_role("link", name="Pàgina «Pàgina inventada»")).to_be_visible()
    shot("fitxa-de-la-foto")

    photo(admin, "Un grup al port", (150, 90, 40), shows_people=True)
    opened(page, live_server)
    page.get_by_label("Cerca una foto").fill("ESTIU")
    page.get_by_role("button", name="Filtra").click()
    expect(page.locator("#llistat-resum")).to_have_text("1 foto")
    assert "estiu" not in page.url.lower()
    page.get_by_role("link", name="Una barca blava").click()
    page.locator("summary", has_text="Retira la foto").click()
    page.get_by_label("Motiu de la retirada").fill("Ho demana l'autora")
    shot("retira-una-foto-en-us")
    key = MediaAsset.objects.get(alt_text="Una barca blava").key
    page_checks.expect(400, reverse("administration:website_library_retire", args=[key]))
    page.get_by_role("button", name="Retira la foto").click()
    expect(page.locator("#retira-confirmed_error")).to_contain_text("es fa servir")
    page.get_by_label("Motiu de la retirada").fill("Ho demana l'autora")
    page.get_by_label("Sé on surt i la vull retirar igualment").check()
    page.get_by_role("button", name="Retira la foto").click()
    expect(page.get_by_text("Foto retirada")).to_be_visible()
    shot("biblioteca")


def test_who_uploaded_a_photo_corrects_its_text_without_managing_the_library(
    page, live_server, transactional_db, shot
):
    """ENC-182 (P-1378 B): qui només edita pàgines corregeix tres camps de la seva foto."""
    writer = make_admin("comunicacio.textos", "communications_manager", without=(media.PERMISSION,))
    web = pages.save_page(None, actor=writer, slug="inventada", title="Pàgina inventada")[0]
    upload = SimpleUploadedFile("barca.jpg", picture((20, 90, 140)))
    asset = pages.upload_photo(web, upload, writer, alt_text="Una varca", author="Autora Inventada",
                               licence_note="Cedida al club", shows_people=False)  # fmt: skip
    login_admin(page, live_server.url, writer.login)
    opened(page, live_server, "website_library_photo", asset.key)
    expect(page.get_by_text("Has pujat aquesta foto")).to_be_visible()
    expect(page.get_by_text("Retira la foto")).to_have_count(0)
    expect(page.get_by_text("S'hi veuen persones?")).to_have_count(0)
    page.get_by_label("Text alternatiu").fill("Una barca blava")
    shot("corregeix-la-seva-foto")
    page.get_by_role("button", name="Desa", exact=True).click()
    expect(page.get_by_text("Dades de la foto desades.")).to_be_visible()
    expect(page.get_by_role("heading", level=1)).to_have_text("Una barca blava")


def test_move_several_photos_and_undo_it(page, live_server, admin, shot):
    folder = MediaFolder.objects.create(name="Curs de nit")
    for index, name in enumerate(("Una barca", "El port", "Una gorgònia")):
        photo(admin, name, (30 + 60 * index, 90, 140))
    opened(page, live_server)
    for name in ("Una barca", "El port"):
        page.get_by_role("checkbox", name=f"Tria «{name}»").check()
    page.get_by_label("Mou les triades a").select_option(label="Curs de nit")
    shot("biblioteca-triades")
    page.get_by_role("button", name="Mou les fotos").click()
    expect(page.get_by_text("2 fotos mogudes.")).to_be_visible()
    assert folder.photos.count() == 2
    shot("biblioteca-mogudes")
    page.get_by_role("button", name="Desfés l'últim moviment").click()
    expect(page.get_by_text("2 fotos tornen a la seva carpeta.")).to_be_visible()
    assert folder.photos.count() == 0


def test_shift_and_space_when_the_click_does_not_carry_the_key(page, live_server, admin):
    """MAN-90: a Firefox, el clic que fa l'espai no diu que Maj és premuda. Es refà aquí el que
    envia Firefox, perquè també es provi amb Chromium."""
    three_photos(admin)
    opened(page, live_server)
    status = page.locator("[data-triades]")
    press = """(box, shift) => {
      box.dispatchEvent(new KeyboardEvent("keydown", {key: " ", shiftKey: shift, bubbles: true}));
      box.click();
    }"""
    box_of(page, "Una gorgònia").evaluate(press, False)
    box_of(page, "Una barca").evaluate(press, True)
    expect(status).to_have_text("3 fotos triades")
    page.get_by_role("button", name="Desmarca").click()
    box_of(page, "Una gorgònia").evaluate(press, False)  # la tecla no es recorda per al següent
    box_of(page, "Una barca").click()
    expect(status).to_have_text("2 fotos triades")


def test_the_photo_of_an_activity_on_its_public_page(page, live_server, admin, shot):
    Setting.objects.filter(key=render.IMAGES).update(initial_value=True)
    outing = an_outing(make_admin("cursos.fotos", "courses_manager"), title="Sortida inventada")
    Activity.objects.filter(pk=outing.pk).update(
        status=Activity.Status.OPEN, published_at=timezone.now()
    )
    asset = photo(admin, "Una gorgònia vermella", (170, 40, 60))
    opened(page, live_server, "website_library_use", asset.key)
    section = page.get_by_role("region", name="Una sortida o un curs")
    section.get_by_label("On la vols posar?").select_option(index=1)
    section.get_by_role("button", name="Posa-la a l'activitat").click()
    expect(page.get_by_role("button", name="Treu-la de «Sortida inventada»")).to_be_visible()
    shot("foto-posada-a-una-activitat")
    page.goto(live_server.url + reverse("activities:public_detail", args=[outing.pk]))
    expect(page.get_by_role("img", name="Una gorgònia vermella")).to_be_visible()
    expect(page.get_by_text("Foto: Autora Inventada")).to_be_visible()
    shot("fitxa-publica-amb-foto")


def test_use_a_photo_in_a_news_item(page, live_server, admin, shot):
    asset = photo(admin, "Una gorgònia vermella", (170, 40, 60))
    news.save_news(None, actor=admin, title="Notícia inventada", slug="inventada", body="Text",
                   date="2026-05-01")  # fmt: skip
    pages.save_page(None, actor=admin, slug="inventada", title="Pàgina inventada")
    opened(page, live_server, "website_library_photo", asset.key)
    page.get_by_role("link", name="Fes-la servir").click()
    shot("fes-la-servir")
    section = page.get_by_role("region", name="Una notícia")
    section.get_by_label("On la vols posar?").select_option(label="Notícia inventada")
    section.get_by_role("button", name="Posa-la a la notícia").click()
    expect(page.get_by_text("Foto posada a la notícia «Notícia inventada».")).to_be_visible()
    section = page.get_by_role("region", name="Una pàgina")
    section.get_by_label("On la vols posar?").select_option(label="Pàgina inventada")
    section.get_by_role("button", name="Posa-la a la pàgina").click()
    expect(page).to_have_url(re.compile(r"\?bloc=0$"))


def three_photos(admin):
    for index, name in enumerate(("Una barca", "El port", "Una gorgònia")):
        photo(admin, name, (30 + 60 * index, 90, 140))


def tile(page, name):
    return page.locator(".fototeca-foto", has_text=name).locator(".fototeca-imatge")


def box_of(page, name):
    return page.get_by_role("checkbox", name=f"Tria «{name}»")


def test_select_with_a_rectangle_and_drag_to_a_folder(page, live_server, admin, shot):
    folder = MediaFolder.objects.create(name="Curs de nit")
    three_photos(admin)
    opened(page, live_server)
    status = page.locator("[data-triades]")

    # Un rectangle des del marge de la graella fins al final: totes triades.
    page.locator(".fototeca-graella").evaluate("e => e.scrollIntoView({block: 'center'})")
    grid = page.locator(".fototeca-graella").bounding_box()
    page.mouse.move(grid["x"] + grid["width"] - 2, grid["y"] + grid["height"] - 2)
    page.mouse.down()
    page.mouse.move(grid["x"] + 2, grid["y"] + 2, steps=8)
    page.mouse.up()
    expect(status).to_have_text("3 fotos triades")
    page.get_by_role("button", name="Desmarca").click()
    expect(status).to_be_empty()

    # Amb Maj, de l'última tocada fins a aquesta; també amb el teclat.
    box_of(page, "Una gorgònia").press("Space")
    box_of(page, "Una barca").press("Shift+Space")
    expect(status).to_have_text("3 fotos triades")
    box_of(page, "Una gorgònia").press("Space")
    expect(status).to_have_text("2 fotos triades")
    tile(page, "Una gorgònia").click()  # amb alguna triada, la imatge la tria o la treu
    expect(status).to_have_text("3 fotos triades")
    shot("biblioteca-rectangle")

    # Arrossegades a la carpeta, hi van.
    start = tile(page, "El port").bounding_box()
    target = page.locator(f'[data-carpeta="{folder.pk}"]')
    end = target.bounding_box()
    page.mouse.move(start["x"] + start["width"] / 2, start["y"] + start["height"] / 2)
    page.mouse.down()
    page.mouse.move(end["x"] + end["width"] / 2, end["y"] + end["height"] / 2, steps=10)
    expect(target).to_have_class(re.compile("es-sobre"))
    expect(page.locator(".fototeca-pila b")).to_have_text("3")
    shot("biblioteca-arrossega")
    page.mouse.up()
    expect(page.get_by_text("3 fotos mogudes.")).to_be_visible()
    assert folder.photos.count() == 3


def test_with_nothing_selected_the_image_opens_the_photo(page, live_server, admin):
    three_photos(admin)
    opened(page, live_server)
    tile(page, "El port").click()
    expect(page.get_by_role("heading", level=1)).to_be_visible()
    expect(page).to_have_url(re.compile(r"/web/biblioteca/[0-9a-f-]+/$"))


def test_on_a_phone_selecciona_shows_the_boxes(page, live_server, admin, shot):
    three_photos(admin)
    page.set_viewport_size({"width": 390, "height": 844})
    opened(page, live_server)
    expect(box_of(page, "El port")).to_be_hidden()
    page.get_by_role("button", name="Selecciona").click()
    tile(page, "El port").click()
    expect(box_of(page, "El port")).to_be_checked()
    expect(page.locator("[data-triades]")).to_have_text("1 foto triada")
    shot("biblioteca-selecciona")  # la captura canvia la mida de la finestra
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_role("button", name="Fet").click()
    expect(box_of(page, "El port")).to_be_hidden()
