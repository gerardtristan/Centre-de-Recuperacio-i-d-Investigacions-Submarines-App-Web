"""Editor de la web de principi a fi (T-M07-28, decisió 106; addenda M07): el President crea una
pàgina des d'una plantilla, n'edita un bloc, l'arrossega, la mira a la vista prèvia, la programa,
la publica, la torna a canviar i en restaura la primera versió. Pantalles a 1280, 390 i 320 px.
«Publicar → veure» (T-M07-05): després de cada publicació, la pàgina pública `/<slug>/` mostra
la versió publicada. T-M07-39: l'àncora del bloc de títol i «Activitats» del menú públic. Dades
inventades."""

import re

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.website.models import MenuItem, Page, PageDraft, PageVersion

from .conftest import login_admin, make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]
SLUG = "cursos-inventada"


def kinds():
    return [b["kind"] for b in PageDraft.objects.get(page__slug=SLUG).blocks]


def test_create_edit_preview_schedule_publish_and_restore(
    page, live_server, transactional_db, review
):
    president = make_admin("presidencia.prova", "president")
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    page.get_by_label("Títol").fill("Cursos (inventada)")
    page.get_by_label("Adreça").fill(SLUG)
    page.get_by_role("radio", name="Secció").check()
    page.get_by_role("button", name="Crea l'esborrany").click()
    blocks = page.locator("[data-editor-blocs]")
    # La plantilla Secció: títol, text, imatge i botó (T-M07-20b).
    expect(blocks.get_by_role("link", name="Títol · Formació i cursos")).to_be_visible()
    assert kinds()[:2] == ["heading", "text"]
    # Sense fotos a la biblioteca, la imatge de l'exemple no es podria publicar: es treu.
    blocks.get_by_role("link", name="Imatge", exact=True).click()
    page.wait_for_url(re.compile(r"\?bloc=\d+$"))
    page.get_by_role("button", name=re.compile(r"^Treu")).click()
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    assert "image" not in kinds()

    # Editar un bloc: el títol.
    blocks.get_by_role("link", name=re.compile("^Títol")).click()
    page.get_by_role("textbox", name="Text", exact=True).fill("Cursos de busseig (inventat)")
    page.get_by_role("button", name="Desa el bloc").click()
    expect(blocks.get_by_role("link", name="Títol · Cursos de busseig (inventat)")).to_be_visible()

    # Arrossegar: el text passa a dalt.
    page.wait_for_load_state()  # sense editor-web.js, arrossegar no desa res (ENC-060)
    handle = page.locator("[data-nansa]")
    handle.nth(1).drag_to(handle.nth(0))
    page.wait_for_url(re.compile(r"/pagines/\d+/$"))
    assert kinds()[:2] == ["text", "heading"]

    # Vista prèvia: el títol nou hi és.
    preview = page.frame_locator("[data-vista-previa]")
    expect(preview.get_by_text("Cursos de busseig (inventat)")).to_be_visible()
    review("editor-principi-a-fi-esborrany")

    # Publicar: versió 1.
    page.get_by_label("Nota de la versió (opcional)").fill("Primera (inventada)")
    page.get_by_role("button", name="Publica l'esborrany").click()
    expect(page.get_by_text("Publicada la versió 1.")).to_be_visible()
    web = Page.objects.get(slug=SLUG)
    assert web.status == Page.Status.PUBLISHED
    first = PageVersion.objects.get(page=web, number=1).blocks
    assert any(b.get("text") == "Cursos de busseig (inventat)" for b in first)
    editor_url = f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}"

    # Publicar → veure: la web pública mostra la versió 1 (T-M07-05).
    page.goto(f"{live_server.url}/{SLUG}/")
    expect(page.get_by_text("Cursos de busseig (inventat)")).to_be_visible()
    review("editor-principi-a-fi-publica")
    page.goto(editor_url)

    # Canviar i publicar la versió 2.
    blocks.get_by_role("link", name=re.compile("^Títol")).click()
    page.get_by_role("textbox", name="Text", exact=True).fill("Cursos d'hivern (inventat)")
    page.get_by_role("button", name="Desa el bloc").click()
    page.get_by_role("button", name="Publica l'esborrany").click()
    expect(page.get_by_text("Publicada la versió 2.")).to_be_visible()
    page.goto(f"{live_server.url}/{SLUG}/")
    expect(page.get_by_text("Cursos d'hivern (inventat)")).to_be_visible()
    page.goto(editor_url)

    # Programar un canvi i anul·lar-lo.
    page.get_by_role("link", name="Versions i programació").click()
    page.get_by_label("Dia i hora").fill("2030-12-01T09:00")
    page.get_by_role("button", name="Programa", exact=True).click()
    expect(page.get_by_text("Acció programada.")).to_be_visible()
    page.get_by_role("button", name="Anul·la").click()
    expect(page.get_by_text("Acció anul·lada.")).to_be_visible()

    # Restaurar la versió 1: es publica com a versió 3 amb el mateix contingut.
    page.goto(editor_url)
    page.get_by_role("button", name="Torna a aquesta versió 1").click()
    expect(page.get_by_text("Publicada la versió 3.")).to_be_visible()
    assert PageVersion.objects.get(page=web, number=3).blocks == first
    expect(blocks.get_by_role("link", name="Títol · Cursos de busseig (inventat)")).to_be_visible()
    review("editor-principi-a-fi-restaurada")
    page.goto(f"{live_server.url}/{SLUG}/")
    expect(page.get_by_text("Cursos de busseig (inventat)")).to_be_visible()
    expect(page.get_by_text("Cursos d'hivern (inventat)")).to_have_count(0)


def test_the_initial_pages_of_cris1954_are_in_the_editor(
    page, live_server, transactional_db, review, page_checks
):
    """T-M07-37: després de carregar les pàgines inicials, «Inici» s'obre a l'editor amb el
    contingut de cris1954.cat i el menú té les mateixes entrades."""
    from apps.website import initial_pages, pages

    president = make_admin("presidencia.prova", "president", "administrator")
    # La càrrega reordena enllaços de les migracions, que la neteja de l'e2e no torna enrere.
    orders = dict(MenuItem.objects.values_list("pk", "order"))
    try:
        initial_pages.load(president)
        login_admin(page, live_server.url, president.login)
        web = Page.objects.get(slug="inici")
        page.goto(
            f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}"
        )
        expect(
            page.locator("[data-editor-blocs]").get_by_role(
                "link", name="Imatge amb text · Qui som"
            )
        ).to_be_visible()
        preview = page.frame_locator("[data-vista-previa]")
        expect(preview.get_by_text("On som", exact=True)).to_be_visible()
        # T-M07-39 (P-720 A): els títols de la portada porten l'àncora on van les entrades del menú.
        for anchor in ("qui-som", "serveis", "on-som"):
            expect(preview.locator(f"h2#{anchor}")).to_have_count(1)
        review("editor-pagina-inicial")
        page.locator("[data-editor-blocs]").get_by_role(
            "link", name="Títol · Serveis - Què fem"
        ).click()
        anchor = page.get_by_label("Àncora (opcional)")
        expect(anchor).to_have_value("serveis")
        anchor.fill("Serveis i cursos")
        action = reverse("administration:website_page_editor_action", args=[web.pk])
        page_checks.expect(400, action)  # el formulari amb l'error
        page.get_by_role("button", name="Desa el bloc").click()
        expect(page.get_by_text("només pot tenir lletres minúscules").first).to_be_visible()
        review("editor-bloc-titol-ancora")
        page.goto(f"{live_server.url}{reverse('administration:website_menu')}")
        expect(page.get_by_role("link", name="Coneix la teva Federativa!")).to_be_visible()
        review("menu-cris1954")
        # P-751 B: «Activitats» porta a la llista del 02 i la galeria de cartells, a «Més».
        gallery = Page.objects.get(slug="galeria-d-activitats")
        pages.publish_page(gallery, [{"kind": "text", "body": "Cartells (inventat)."}], president)
        page.context.clear_cookies()
        page.goto(f"{live_server.url}{reverse('website:news_list')}")
        page.locator(".nav-mes summary").click()
        menu = page.locator(".menu-public")
        expect(menu.get_by_role("link", name="Activitats", exact=True)).to_have_attribute(
            "href", "/activitats/"
        )
        expect(menu.get_by_role("link", name="Galeria d'activitats")).to_have_attribute(
            "href", "/galeria-d-activitats/"
        )
        review("menu-public-activitats")
    finally:
        for pk, order in orders.items():
            MenuItem.objects.filter(pk=pk).update(order=order)


def test_the_legal_pages_say_they_are_provisional_until_the_editor_removes_the_notice(
    page, live_server, transactional_db, review
):
    """ENC-067 (P-1132 C, P-730 B i P-726 B, decisió 131)."""
    from apps.activities.models import Activity
    from apps.activities.tests.helpers import a_course, an_entry
    from apps.website import initial_pages, pages

    president = make_admin("presidencia.prova", "president", "administrator")
    manager = make_admin("cursos.prova", "courses_manager")
    a_course(manager, an_entry(manager, name="Curs inventat B1"), title="Curs inventat B1")
    Activity.objects.update(status="open", published_at=timezone.now())
    orders = dict(MenuItem.objects.values_list("pk", "order"))
    try:
        initial_pages.load(president)
        legal = Page.objects.get(slug="avis-legal")
        for slug in ("avis-legal", "politica-de-galetes"):
            pages.publish_draft(Page.objects.get(slug=slug), president)
            page.goto(f"{live_server.url}/{slug}/")
            expect(page.get_by_text("Text provisional", exact=True)).to_be_visible()
            review(slug)
        # «formacio» és d'una migració i la neteja de l'e2e no la torna enrere: el seu contingut es
        # publica en una altra pàgina.
        courses = PageDraft.objects.get(page__slug="formacio").blocks
        web = pages.save_page(None, actor=president, slug=SLUG, title="Formació i cursos")[0]
        pages.publish_page(web, courses, president)
        page.goto(f"{live_server.url}/{SLUG}/")
        expect(page.get_by_role("link", name="Curs inventat B1")).to_be_visible()
        review("formacio")

        login_admin(page, live_server.url, president.login)
        editor = reverse("administration:website_page_editor", args=[legal.pk])
        page.goto(f"{live_server.url}{editor}")
        page.locator("[data-editor-blocs]").get_by_role(
            "link", name="Avís destacat · Text provisional"
        ).click()
        page.wait_for_url(re.compile(r"\?bloc=\d+$"))
        page.get_by_role("button", name=re.compile(r"^Treu")).click()
        expect(page.get_by_text("Esborrany desat.")).to_be_visible()
        pages.publish_draft(legal, president)
        page.goto(f"{live_server.url}/avis-legal/")
        expect(page.get_by_role("heading", name="Ús del lloc web")).to_be_visible()
        expect(page.get_by_text("Text provisional", exact=True)).to_have_count(0)
    finally:
        for pk, order in orders.items():
            MenuItem.objects.filter(pk=pk).update(order=order)


def test_ca_m07_04_without_activities_the_visitor_sees_it_and_the_newsletter_link(
    page, live_server, transactional_db, review
):
    """T-M07-46: el bloc «Properes activitats» sense cap activitat oberta, amb el butlletí encès."""
    from apps.core.models import Setting
    from apps.website import newsletter, pages

    president = make_admin("presidencia.prova", "president")
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    web = pages.save_page(None, actor=president, slug="buida-inventada", title="Buida")[0]
    block = {"kind": "upcoming_activities", "title": "Properes activitats", "count": 3}
    pages.publish_page(web, [{**block, "layout": "cards"}], president)
    page.goto(f"{live_server.url}/buida-inventada/")
    expect(page.get_by_text("Ara no hi ha cap activitat oberta.")).to_be_visible()
    link = page.get_by_role("link", name="Subscriu-te al butlletí per saber quan n'obrim de noves")
    expect(link).to_have_attribute("href", reverse("website:newsletter"))
    review("portada-sense-activitats")
