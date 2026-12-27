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


def test_names_panel_copy_and_paste_the_reviewer_and_a_lost_connection(
    page, live_server, transactional_db, review, page_checks
):
    """Criteris 4 a 7: noms curts amb icona, «Contingut» i «Aspecte», l'avís del revisor que porta
    al bloc, Ctrl+C i Ctrl+V (també en una altra pàgina) i la connexió perduda."""
    from apps.core.models import Setting

    Setting.objects.filter(key="website.autosave_seconds").update(initial_value=3)
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="copia-inventada", title="Inventada")[0]
    other = pages.save_page(None, actor=president, slug="desti-inventat", title="Destí")[0]
    long = "Sortides **al mar** 🤿 cada diumenge de l'any, també a l'hivern"
    blocks = [{"kind": "heading", "text": "Massa avall", "level": 3},
              {"kind": "quote", "text": long},
              {"kind": "heading", "text": "Apartat", "level": 2}]  # fmt: skip
    pages.save_draft(web, blocks, president)
    pages.save_draft(other, [{"kind": "heading", "text": "Destí", "level": 2}], president)
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    page.wait_for_load_state()
    items = page.locator("[data-editor-blocs] li")
    text = page.get_by_role("textbox", name="Text", exact=True)
    bar = page.get_by_role("form", name="Accions del bloc triat")

    # Criteri 4: a la llista, icona i nom curt, sense Markdown ni emojis.
    expect(items.nth(1).locator("svg")).to_have_count(1)
    name = items.nth(1).locator("[data-nom]").inner_text()
    assert name.startswith("Cita · Sortides al mar cada diumenge") and len(name) <= 40
    assert "🤿" not in name and "*" not in name

    # Criteri 7: l'avís del revisor porta al seu bloc, sense carregar res.
    page.evaluate(MARK)
    page.get_by_role("link", name="Hi ha un títol de nivell 3").click()
    expect(text).to_have_value("Massa avall")
    expect(page.locator("[data-editor-blocs] [aria-current] a")).to_be_focused()
    assert page.evaluate(STATE)[:2] == [1, 1]

    # El panell: «Contingut» i «Aspecte», amb el ratolí i amb les fletxes.
    page.locator("[data-editor-blocs] a", has_text="Cita").click()
    expect(text).to_have_value(long)
    expect(page.get_by_role("tab", name="Contingut")).to_have_attribute("aria-selected", "true")
    page.get_by_role("tab", name="Aspecte").click()
    expect(page.get_by_label("Fons")).to_be_visible()
    expect(text).to_be_hidden()
    review("editor-panell-aspecte")
    page.get_by_role("tab", name="Aspecte").press("ArrowLeft")
    expect(page.get_by_role("tab", name="Contingut")).to_be_focused()
    expect(text).to_be_visible()

    # Criteri 5: Ctrl+C copia el bloc triat i Ctrl+V l'enganxa; també en una altra pàgina.
    page.locator("h1").click()  # fora de cap camp: la drecera és de l'editor
    page.keyboard.press("Control+c")
    expect(page.get_by_text("Bloc copiat.")).to_be_visible()
    page.keyboard.press("Control+v")
    expect(items).to_have_count(4)
    expect(items.nth(2)).to_have_attribute("aria-current", "true")
    assert texts("copia-inventada")[1:3] == [long, long]
    review("editor-copia-enganxa")
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[other.pk])}")
    page.wait_for_load_state()
    page.get_by_role("button", name="Enganxa el bloc copiat").click()
    expect(items).to_have_count(2)
    assert texts("desti-inventat") == ["Destí", long]

    # Criteri 6: sense connexió, l'editor ho diu, guarda el que s'ha fet i ho torna a enviar.
    page.locator("[data-editor-blocs] a", has_text="Destí").click()
    expect(text).to_have_value("Destí")
    page_checks.ignore("ERR_INTERNET_DISCONNECTED")  # la prova talla la connexió a propòsit
    page.context.set_offline(True)
    text.fill("Escrit sense connexió")
    bar.get_by_role("button", name="Avall").click()
    lost = page.get_by_text("S'ha perdut la connexió.")
    expect(lost).to_be_visible()
    review("editor-sense-connexio")
    assert texts("desti-inventat") == ["Destí", long]  # res no ha arribat al servidor
    page.context.set_offline(False)
    page.evaluate("window.dispatchEvent(new Event('online'))")
    expect(items.nth(1)).to_contain_text("Títol · Escrit sense connexió")
    expect(lost).to_be_hidden()
    assert texts("desti-inventat") == [long, "Escrit sense connexió"]
