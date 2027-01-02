"""Editor de la web (T-M07-06a, decisió 106), al navegador: el President crea una pàgina, hi
afegeix blocs, n'omple un, l'arrossega per la nansa, el mou amb «Amunt», l'amaga i desfà amb el
teclat (Ctrl+Z). Pantalles a 1280, 390 i 320 px. Dades inventades."""

import re

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.website.models import Page, PageDraft

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def blocks_of(slug):
    return PageDraft.objects.get(page__slug=slug).blocks


def add_block(page, name):
    """Afegeix un bloc des del tauler (ENC-160), després del triat."""
    page.get_by_role("button", name="Afegeix un bloc", exact=True).click()
    page.get_by_role("dialog").get_by_role("button", name=name, exact=True).click()


def test_the_president_edits_the_blocks_of_a_page(page, live_server, transactional_db, review):
    president = make_admin("presidencia.prova", "president")
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    expect(page.get_by_role("heading", name="Pàgines", exact=True)).to_be_visible()
    review("editor-pagines")
    page.get_by_label("Títol").fill("Sortides (inventada)")
    page.get_by_label("Adreça").fill("sortides-inventada")
    page.get_by_role("button", name="Crea l'esborrany").click()
    expect(page.get_by_role("heading", name="Editor: Sortides (inventada)")).to_be_visible()
    # Comença amb l'exemple de la plantilla (T-M07-20b): aquí, des d'una pàgina buida.
    from apps.website import pages

    pages.save_draft(Page.objects.get(slug="sortides-inventada"), [], president)
    page.reload()

    for kind in ("Títol", "Text"):
        add_block(page, kind)
        expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    page.get_by_role("textbox", name="Text", exact=True).fill("Sortim cada **diumenge**.")
    page.get_by_role("button", name="Desa el bloc").click()
    expect(page.get_by_role("link", name="Text", exact=True)).to_be_visible()
    review("editor-bloc")

    page.wait_for_load_state()  # sense editor-web.js, arrossegar no desa res (ENC-060)
    handle = page.locator("[data-nansa]")
    handle.nth(1).drag_to(handle.nth(0))
    page.wait_for_url(re.compile(r"/pagines/\d+/$"))  # el servidor ha desat l'ordre nou
    expect(page.locator("[data-editor-blocs] li").first).to_contain_text("Text")
    assert [b["kind"] for b in blocks_of("sortides-inventada")] == ["text", "heading"]

    page.locator("[data-editor-blocs] a", has_text="Text").click()
    page.get_by_role("button", name="Avall").click()
    # ENC-158: ja no es carrega la pàgina; la llista diu quan el servidor ha desat.
    expect(page.locator("[data-editor-blocs] li").first).to_contain_text("Títol")
    assert [b["kind"] for b in blocks_of("sortides-inventada")] == ["heading", "text"]
    page.get_by_role("button", name="Amaga").click()
    expect(page.locator("[data-editor-blocs]").get_by_text("Amagat")).to_be_visible()
    page.wait_for_load_state()  # la drecera també és d'editor-web.js
    page.locator("h1").click()  # fora de cap camp: la drecera és de l'editor
    page.keyboard.press("Control+z")
    expect(page.locator("[data-editor-blocs]").get_by_text("Amagat")).to_have_count(0)
    assert not blocks_of("sortides-inventada")[1].get("hidden")


def test_the_preview_selects_a_block_and_autosaves(page, live_server, transactional_db, review):
    """T-M07-06b: clicar un bloc a la vista prèvia el tria i el formulari es desa sol."""
    from apps.core.models import Setting
    from apps.website import pages

    Setting.objects.filter(key="website.autosave_seconds").update(initial_value=5)
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="previa-inventada", title="Prèvia")[0]
    blocks = [{"kind": "heading", "text": "Benvinguts", "level": 2},
              {"kind": "quote", "text": "El mar ens uneix (inventada)."}]  # fmt: skip
    pages.save_draft(web, blocks, president)
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    preview = page.frame_locator("[data-vista-previa]")
    preview.locator('[data-bloc="1"]').click()
    expect(page.get_by_role("heading", name="Cita", exact=True)).to_be_visible()
    page.wait_for_load_state()  # sense editor-web.js, el que s'escriu no es desa sol (ENC-060)
    page.get_by_role("textbox", name="Text", exact=True).fill("El mar ens uneix des de 1954.")
    expect(page.locator("[data-desat-estat]")).to_have_text("Desat fa un moment", timeout=15000)
    expect(preview.get_by_text("El mar ens uneix des de 1954.")).to_be_visible()
    assert blocks_of("previa-inventada")[1]["text"] == "El mar ens uneix des de 1954."
    review("editor-previa")


def test_versions_compare_schedule_retire_and_recover(page, live_server, transactional_db, review):
    """T-M07-22: comparar l'esborrany amb la versió publicada, programar i anul·lar, retirar i
    recuperar la pàgina."""
    from apps.website import pages

    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="versions-inventada", title="Versions")[0]
    pages.publish_page(web, [{"kind": "heading", "text": "Benvinguts", "level": 2}], president)
    new = [{"kind": "heading", "text": "Benvinguts al club", "level": 2}]
    pages.save_draft(web, new, president)
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    page.get_by_role("link", name="Versions i programació").click()
    expect(page.get_by_role("heading", name="Versions", exact=True)).to_be_visible()
    expect(page.get_by_text("Canviat")).to_be_visible()
    page.get_by_label("Dia i hora").fill(f"{timezone.localdate().year + 3}-12-01T09:00")
    page.get_by_role("button", name="Programa", exact=True).click()
    expect(page.get_by_text("Acció programada.")).to_be_visible()
    review("editor-versions")
    page.get_by_role("button", name="Anul·la").click()
    expect(page.get_by_text("Acció anul·lada.")).to_be_visible()
    page.get_by_role("button", name="Retira la pàgina").click()
    expect(page.get_by_text("Pàgina retirada. Es pot recuperar.")).to_be_visible()
    page.get_by_role("button", name="Recupera la pàgina").click()
    expect(page.get_by_text("Pàgina recuperada en esborrany.", exact=False)).to_be_visible()


GOOGLE = ("google", "youtube", "ytimg", "gstatic", "doubleclick", "ggpht")


def test_ca_m07_25_no_request_to_google_before_the_click(
    page, live_server, transactional_db, review
):
    """T-M07-23: amb `website.youtube_enabled` encès, el bloc de vídeo no demana res a cap domini
    de Google fins que es prem; després, només a youtube-nocookie.com (aquí, una resposta falsa)."""
    from apps.core.models import Setting
    from apps.website import pages

    Setting.objects.filter(key="website.youtube_enabled").update(initial_value=True)
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="video-inventat", title="Vídeo")[0]
    blocks = [{"kind": "video", "source": "youtube", "youtube_id": "dQw4w9WgXcQ",
               "title": "Immersió inventada"}]  # fmt: skip
    pages.save_draft(web, blocks, president)
    login_admin(page, live_server.url, president.login)
    hosts = []
    page.on("request", lambda request: hosts.append(request.url.split("/")[2]))
    page.route("https://www.youtube-nocookie.com/**", lambda route: route.fulfill(
        status=200, content_type="text/html", body="<p>video fals</p>"))  # fmt: skip
    page.goto(f"{live_server.url}{reverse('administration:website_page_preview', args=[web.pk])}")
    notice = (
        "En prémer, es carrega el vídeo des de YouTube (Google), que pot desar galetes i saber "
        "que l'has vist."
    )
    button = page.get_by_role("button", name=notice)
    expect(button).to_be_visible()
    page.wait_for_load_state("networkidle")
    assert not [h for h in hosts if any(g in h for g in GOOGLE)]
    review("video-abans-del-clic")
    assert not [h for h in hosts if any(g in h for g in GOOGLE)]
    button.click()
    expect(page.frame_locator("iframe").get_by_text("video fals")).to_be_visible()
    google = {h for h in hosts if any(g in h for g in GOOGLE)}
    assert google == {"www.youtube-nocookie.com"}


def test_a_new_page_from_a_template_starts_with_its_example(
    page, live_server, transactional_db, review
):
    """T-M07-20b: una pàgina nova amb la plantilla Portada obre l'editor amb el seu exemple."""
    president = make_admin("presidencia.prova", "president")
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    page.get_by_label("Títol").fill("Inici (inventada)")
    page.get_by_label("Adreça").fill("inici-inventada")
    page.get_by_role("radio", name="Portada").check()
    page.get_by_role("button", name="Crea l'esborrany").click()
    blocks = page.locator("[data-editor-blocs]")
    expect(blocks.get_by_text("Imatge amb text · Qui som")).to_be_visible()
    expect(blocks.get_by_text("Crida «Fes-te soci» · Fes-te soci")).to_be_visible()
    review("editor-plantilla-portada")


def test_the_photo_picker_has_two_tabs(page, live_server, transactional_db, review):
    """T-M07-30 (RN-M07-22, CA-M07-31): el selector de fotos té «Biblioteca de la web» i «Fotos
    d'activitats»; a la segona, només les publicables amb consentiment (P-41 encès aquí)."""
    from django.utils import timezone

    from apps.activities import environment, environment_photos
    from apps.activities.models import Activity
    from apps.activities.tests.test_environment import env_outing
    from apps.activities.tests.test_environment_photos import upload
    from apps.core.models import Setting
    from apps.website import pages

    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=True)
    manager = make_admin("cursos.prova", "courses_manager")
    done = env_outing(manager, title="Neteja inventada del port")
    Activity.objects.filter(pk=done.pk).update(published_at=timezone.now())
    done.refresh_from_db()
    environment.record_results(done, by=manager, waste_grams=1000)
    shown = environment_photos.mark_publishable(upload(done, manager), by=manager)
    hidden = upload(done, manager, shows_people=True)  # sense consentiment: no hi surt
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="fotos-inventada", title="Fotos")[0]
    pages.save_draft(web, [{"kind": "image", "width": "normal"}], president)

    login_admin(page, live_server.url, president.login)
    url = reverse("administration:website_page_editor", args=[web.pk])
    page.goto(f"{live_server.url}{url}?bloc=0")
    tab = page.get_by_role("tab", name="Fotos d'activitats")
    expect(page.get_by_role("tab", name="Biblioteca de la web")).to_have_attribute(
        "aria-selected", "true"
    )
    tab.click()
    expect(tab).to_have_attribute("aria-selected", "true")
    photo = page.get_by_text("Foto de l'activitat «Neteja inventada del port»")
    expect(photo).to_have_count(1)
    # T-M07-40 (P-41, decisió 110): el selector diu què cal per sortir-hi i quin crèdit porta.
    expect(page.get_by_text("si l'autor no se sap, és «C.R.I.S.»")).to_be_visible()
    # T-DX-180: la miniatura és la foto real, servida amb sessió.
    thumbnail = page.locator(f"img[src*='activitat-{shown.pk}']")
    expect(thumbnail).to_be_visible()
    page.wait_for_function("i => i.complete && i.naturalWidth > 0", arg=thumbnail.element_handle())
    review("editor-selector-fotos")
    photo.click()
    page.get_by_role("button", name="Desa el bloc").click()
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    assert blocks_of("fotos-inventada")[0]["media"] == f"activitat-{shown.pk}"
    assert f"activitat-{hidden.pk}" not in page.content()
    # En tornar-hi, s'obre la pestanya de la foto triada.
    expect(page.get_by_role("tab", name="Fotos d'activitats")).to_have_attribute(
        "aria-selected", "true"
    )


def test_t_m07_40_image_and_gallery_blocks_show_the_photo_credit(
    page, live_server, transactional_db, review
):
    """T-M07-40 (P-41, decisió 110): a la vista prèvia, el bloc d'imatge i el de galeria porten el
    crèdit al `figcaption`, «Foto: autor» o, sense autor conegut, «Foto: C.R.I.S.». Fotos del club
    de `static/img/web` (decisió 107); imatges enceses només per a la prova."""
    from django.conf import settings

    from apps.core.models import Setting
    from apps.website import media, pages

    Setting.objects.filter(key="website.public_images_enabled").update(initial_value=True)
    president = make_admin("presidencia.prova", "president")
    folder = settings.BASE_DIR / "static" / "img" / "web"
    licence = "Galeria de fotos del club; permís d'imatge (decisió 107)"

    def photo(name, alt, author):
        return str(media.store_image((folder / name).read_bytes(), actor=president, alt_text=alt,
                                     shows_people=False, author=author,
                                     licence_note=licence).key)  # fmt: skip

    star = photo(
        "fauna-estrella-de-mar-vermella.jpg", "Una estrella de mar vermella", "Autora Inventada"
    )
    nudi = photo("fauna-nudibranqui-lila.jpg", "Un nudibranqui lila", media.unknown_author())
    anemone = photo("fauna-anemona-groga.jpg", "Una anèmona groga", media.unknown_author())
    web = pages.save_page(None, actor=president, slug="credits-inventada", title="Crèdits")[0]
    blocks = [
        {"kind": "image", "media": star, "caption": "Estrella al Cap de Creus", "width": "normal"},
        {"kind": "gallery", "media": [nudi, anemone, star], "caption": "Fauna", "columns": 3},
    ]
    pages.save_draft(web, blocks, president)

    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_preview', args=[web.pk])}")
    image = page.locator("figure.bloc-image figcaption")
    expect(image).to_have_text("Estrella al Cap de Creus · Foto: Autora Inventada")
    expect(page.locator("figure.bloc-gallery figcaption")).to_have_text(
        "Fauna · Fotos: C.R.I.S. i Autora Inventada"
    )
    for img in page.locator("figure img").all():
        page.wait_for_function("i => i.complete && i.naturalWidth > 0", arg=img.element_handle())
    review("web-credits-imatge-galeria")


def test_enc_030_the_title_and_address_of_a_published_page_change(
    page, live_server, transactional_db, review, page_checks
):
    """ENC-030 (b): una adreça repetida es rebutja; amb una de nova, l'antiga hi porta."""
    from apps.website import pages

    president = make_admin("presidencia.prova", "president")
    text = [{"kind": "text", "title": "Benvinguts", "body": "Text inventat."}]
    for slug, title in (("sortides-inventada", "Sortides"), ("cursos-inventats", "Cursos")):
        web = pages.save_page(None, actor=president, slug=slug, title=title)[0]
        pages.publish_page(web, text, president)
    web = Page.objects.get(slug="sortides-inventada")
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    details = page.get_by_role("region", name="Títol i adreça")
    details.get_by_label("Títol", exact=True).fill("Sortides de mar (inventada)")
    details.get_by_label("Adreça").fill("cursos-inventats")
    page_checks.expect(400, reverse("administration:website_page_details", args=[web.pk]))
    details.get_by_role("button", name="Desa el títol i l'adreça").click()
    details = page.get_by_role("region", name="Títol i adreça")
    expect(details.locator(".camp").get_by_text("Ja hi ha una pàgina")).to_be_visible()
    details.scroll_into_view_if_needed()
    review("editor-adreca-repetida")
    details.get_by_label("Adreça").fill("sortides-de-mar")
    details.get_by_role("button", name="Desa el títol i l'adreça").click()
    expect(page.get_by_text("Títol i adreça desats.")).to_be_visible()
    expect(page.get_by_role("heading", name="Editor: Sortides de mar (inventada)")).to_be_visible()
    review("editor-adreca")
    page.goto(f"{live_server.url}/sortides-inventada/")
    page.wait_for_url("**/sortides-de-mar/")
    expect(page.get_by_role("heading", name="Sortides de mar (inventada)").first).to_be_visible()


def test_enc_030_the_file_block_is_added_and_downloaded(
    page, live_server, transactional_db, review
):
    """ENC-030 (c): amb els PDF apagats, «Fitxer» no s'ofereix; encesos, es tria i es baixa."""
    from django.core.files.uploadedfile import SimpleUploadedFile

    from apps.core.models import Setting
    from apps.website import media, pages
    from apps.website.tests.test_pdf_enc065 import plain_pdf

    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="documents-inventats", title="Documents")[0]
    pages.save_draft(web, [{"kind": "heading", "text": "Documents", "level": 2}], president)
    login_admin(page, live_server.url, president.login)
    editor = f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}"
    page.goto(editor)
    kinds = page.locator("[data-tauler]")
    expect(kinds.locator('button[value="image"]')).to_be_attached()
    expect(kinds.locator('button[value="file"], button[value="newsletter"]')).to_have_count(0)

    Setting.objects.filter(key=media.PDF_SWITCH).update(initial_value=True)
    media.upload(SimpleUploadedFile("horari.pdf", plain_pdf()), actor=president,
                 alt_text="Horari de cursos (inventat)", shows_people=False,
                 author="Autora Inventada", licence_note="Cedida al club")  # fmt: skip
    page.goto(editor)
    add_block(page, "Fitxer")
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    page.get_by_label("Fitxer (PDF)").select_option(label="Horari de cursos (inventat)")
    page.get_by_role("textbox", name="Text", exact=True).fill("Horari de cursos")
    page.get_by_role("button", name="Desa el bloc").click()
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    page.goto(f"{editor}?bloc=1")
    review("editor-fitxer")
    page.get_by_role("button", name="Publica l'esborrany").click()
    expect(page.get_by_text("Publicada la versió 1.")).to_be_visible()

    page.goto(f"{live_server.url}/documents-inventats/")
    link = page.get_by_role("link", name="Horari de cursos")
    expect(link).to_be_visible()
    review("web-fitxer")
    with page.expect_download() as download:
        link.click()
    assert download.value.suggested_filename.endswith(".pdf")
