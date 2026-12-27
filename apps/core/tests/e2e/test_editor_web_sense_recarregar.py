"""ENC-158 (decisió 134, lot J), al navegador: triar un bloc a la llista, amb el teclat o a la
vista prèvia no carrega la pàgina ni en mou la posició; «Amunt», «Duplica», «Amaga» i «Treu»
tampoc, i la vista prèvia només rep el bloc que canvia; el que s'escriu es desa abans de moure;
Ctrl+Z desfà. Pantalles a 1280, 390 i 320 px. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.website import pages
from apps.website.models import PageDraft

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

# Una càrrega de la pàgina o de la vista prèvia esborraria la marca.
INNER = "document.querySelector('[data-vista-previa]').contentWindow"
MARK = f"() => {{ window.marca = 1; {INNER}.marca = 1; }}"
STATE = f"() => [window.marca, {INNER}.marca, window.scrollY, {INNER}.scrollY]"


@pytest.fixture(autouse=True)
def _closed_before_the_cleanup(page, transactional_db):
    """L'editor envia peticions tot sol (el desat automàtic) i les accions ja no esperen cap
    càrrega: la pàgina es tanca abans de la neteja de la base de dades, que hi podria xocar."""
    yield
    page.close()


def texts(slug):
    return [b.get("text") for b in PageDraft.objects.get(page__slug=slug).blocks]


def test_choosing_and_moving_a_block_does_not_reload_the_page(
    page, live_server, transactional_db, review
):
    from apps.core.models import Setting

    Setting.objects.filter(key="website.autosave_seconds").update(initial_value=3)
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="sense-recarregar", title="Inventada")[0]
    blocks = [{"kind": "heading", "text": f"Apartat {n}", "level": 2} for n in range(1, 9)]
    blocks.append({"kind": "quote", "text": "El mar ens uneix (inventada)."})
    pages.save_draft(web, blocks, president)
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    page.wait_for_load_state()
    preview = page.frame_locator("[data-vista-previa]")
    items = page.locator("[data-editor-blocs] li")
    text = page.get_by_role("textbox", name="Text", exact=True)
    expect(preview.locator('[data-bloc="8"]')).to_be_visible()
    expect(page.get_by_role("form", name="Accions del bloc triat")).to_be_hidden()

    # Criteri 1: triar un bloc a la llista no carrega res ni mou la posició (ni la de la pàgina
    # ni la de la vista prèvia).
    link = page.locator("[data-editor-blocs] a", has_text="Apartat 3")
    page.evaluate("window.scrollTo(0, 150)")
    link.scroll_into_view_if_needed()
    page.evaluate(MARK)
    page.evaluate(f"{INNER}.scrollTo(0, 120)")
    before = page.evaluate(STATE)
    assert before[:2] == [1, 1]
    link.click()
    expect(text).to_have_value("Apartat 3")
    expect(page.locator("[data-editor-blocs] [aria-current]")).to_contain_text("Apartat 3")
    expect(preview.locator('[data-bloc="2"][data-triat]')).to_have_count(1)
    assert page.evaluate(STATE) == before and page.url.endswith("?bloc=2")
    expect(link).to_be_focused()
    # Amb el teclat: l'enllaç de la llista i Retorn.
    page.locator("[data-editor-blocs] a", has_text="Apartat 1").focus()
    page.keyboard.press("Enter")
    expect(text).to_have_value("Apartat 1")
    assert page.evaluate(STATE) == before
    # I des de la vista prèvia (aquí el navegador sí que hi pot desplaçar el bloc per clicar-lo).
    preview.locator('[data-bloc="8"]').click()
    expect(text).to_have_value("El mar ens uneix (inventada).")
    assert page.evaluate(STATE)[:2] == [1, 1]

    review("editor-bloc-triat")

    # La barra del bloc triat: cada botó desa, i la vista prèvia només mou o rep aquell bloc.
    bar = page.get_by_role("form", name="Accions del bloc triat")
    expect(bar).to_contain_text("Cita · El mar ens uneix")
    bar.get_by_role("button", name="Amunt").click()
    expect(items.nth(7)).to_contain_text("Cita")
    expect(preview.locator('[data-bloc="7"]')).to_contain_text("El mar ens uneix")
    expect(bar.get_by_role("button", name="Amunt")).to_be_focused()
    assert texts("sense-recarregar")[7:] == ["El mar ens uneix (inventada).", "Apartat 8"]
    bar.get_by_role("button", name="Duplica").click()
    expect(items).to_have_count(10)
    expect(preview.locator("[data-bloc]")).to_have_count(10)
    expect(items.nth(8)).to_have_attribute("aria-current", "true")
    bar.get_by_role("button", name="Amaga").click()
    expect(page.locator("[data-editor-blocs]").get_by_text("Amagat")).to_be_visible()
    expect(preview.locator("[data-bloc]")).to_have_count(9)  # un bloc amagat no es pinta
    review("editor-sense-recarregar")
    bar.get_by_role("button", name="Treu").click()
    expect(items).to_have_count(9)
    expect(bar).to_be_hidden()

    # El que s'escriu es desa sol i només canvia aquell bloc; i abans de moure'l, es desa.
    page.locator("[data-editor-blocs] a", has_text="Apartat 1").click()
    text.fill("Benvinguts al club")
    expect(page.locator("[data-desat-estat]")).to_have_text("Desat.", timeout=15000)
    expect(preview.locator('[data-bloc="0"]')).to_contain_text("Benvinguts al club")
    expect(items.first).to_contain_text("Títol · Benvinguts al club")
    text.fill("Escrit just abans de moure")
    bar.get_by_role("button", name="Avall").click()
    expect(items.nth(1)).to_contain_text("Títol · Escrit just abans de moure")
    assert texts("sense-recarregar")[:2] == ["Apartat 2", "Escrit just abans de moure"]

    # Criteri 2, amb el teclat: Ctrl+Z desfà l'última acció i Ctrl+Maj+Z la refà.
    page.locator("h1").click()  # fora de cap camp: la drecera és de l'editor
    page.keyboard.press("Control+z")
    expect(items.first).to_contain_text("Escrit just abans de moure")
    expect(preview.locator('[data-bloc="0"]')).to_contain_text("Escrit just abans de moure")
    page.keyboard.press("Control+Shift+z")
    expect(items.first).to_contain_text("Apartat 2")
    assert texts("sense-recarregar")[:2] == ["Apartat 2", "Escrit just abans de moure"]
    assert page.evaluate(STATE)[:2] == [1, 1]  # en tot el flux, cap càrrega
