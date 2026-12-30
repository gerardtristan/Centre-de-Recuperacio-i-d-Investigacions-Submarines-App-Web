"""La biblioteca de fotos al navegador (ENC-178; RN-M07-29), sense JavaScript propi: pujar,
canviar i retirar una foto; moure'n i desfer-ho; i «Fes-la servir». Sense entrada de menú (DISSENY):
s'hi va per l'adreça. A 1280, 390 i 320 px. Dades i imatges inventades."""

import io
import re

import pytest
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

pytestmark = pytest.mark.e2e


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
