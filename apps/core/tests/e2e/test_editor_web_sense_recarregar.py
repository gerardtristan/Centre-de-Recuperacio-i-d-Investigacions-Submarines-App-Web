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


def state(slug):
    blocks = PageDraft.objects.get(page__slug=slug).blocks
    return [(b.get("text"), bool(b.get("hidden"))) for b in blocks]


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
    expect(page.locator("[data-desat-estat]")).to_have_text("Desat fa un moment", timeout=15000)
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

    # I totes les passes, una darrere l'altra: fins al començament i, refetes, fins al final.
    def press(keys):
        before = state("sense-recarregar")
        page.keyboard.press(keys)
        for _n in range(100):  # el servidor desa la passa abans que la següent
            if state("sense-recarregar") != before:
                expect(page.locator('[data-tros="panell"][inert]')).to_have_count(0)  # acabada
                return
            page.wait_for_timeout(100)
        raise AssertionError(f"{keys} no ha canviat res")

    start = [(block["text"], False) for block in blocks]
    end, steps = state("sense-recarregar"), 0
    while state("sense-recarregar") != start:
        press("Control+z")
        steps += 1
    assert steps >= 7
    expect(items.nth(8)).to_contain_text("Cita")
    for _n in range(steps):
        press("Control+Shift+z")
    assert state("sense-recarregar") == end
    expect(items.nth(1)).to_contain_text("Escrit just abans de moure")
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


# La revisió independent (27/12/2026): dues persones, escriure mentre es desa i errors del servidor.


def slow(page, ms):
    """La xarxa, `ms` més lenta: el que la prova fa tot seguit passa amb la petició en camí."""
    session = page.context.new_cdp_session(page)
    conditions = {"offline": False, "latency": ms, "downloadThroughput": -1, "uploadThroughput": -1}
    session.send("Network.emulateNetworkConditions", conditions)


def hold(page, *paths):
    """Reté la petició següent a un d'aquests camins, fins que la prova la deixa passar."""
    held = []
    page.route(
        lambda url: any(path in url for path in paths), lambda route: held.append(route), times=1
    )
    return held


def headings(*names):
    return [{"kind": "heading", "text": name, "level": 2} for name in names]


def test_what_another_person_changed_is_shown_before_acting_on_it(
    page, live_server, transactional_db, page_checks
):
    from apps.website.models import PageVersion

    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="dues-persones", title="Inventada")[0]
    pages.save_draft(web, headings("Un", "Dos", "Tres"), president)
    login_admin(page, live_server.url, president.login)
    path = reverse("administration:website_page_editor", args=[web.pk])
    action = reverse("administration:website_page_editor_action", args=[web.pk])
    page.goto(f"{live_server.url}{path}")
    page.wait_for_load_state()
    preview = page.frame_locator("[data-vista-previa]")
    items = page.locator("[data-editor-blocs] li")
    bar = page.get_by_role("form", name="Accions del bloc triat")
    changed = page.get_by_text("L'esborrany ha canviat mentrestant")
    expect(preview.locator("[data-bloc]")).to_have_count(3)

    # Una altra persona treu «Un». Aquí es clica «Un» a la vista prèvia, que encara el mostra: el
    # número 0 ja és «Dos». L'editor ho diu, pinta l'esborrany tal com és i no tria cap bloc.
    pages.save_draft(web, headings("Dos", "Tres"), president)
    page_checks.expect(409, path)
    page.evaluate(MARK)
    preview.locator('[data-bloc="0"]').click()
    expect(changed).to_be_visible()
    expect(items).to_have_count(2)
    expect(preview.locator("[data-bloc]")).to_have_count(2)
    expect(preview.get_by_role("heading", name="Un", exact=True)).to_have_count(0)
    expect(bar).to_be_hidden()  # sense «Treu»: no s'esborra «Dos» per error
    assert page.evaluate(STATE)[:2] == [1, 1] and texts("dues-persones") == ["Dos", "Tres"]

    # «Publica», clicat amb una acció en camí, no surt si l'acció acaba en 409: publicaria el que
    # ha desat l'altra persona sense haver-ho vist.
    page.locator("[data-editor-blocs] a", has_text="Dos").click()
    expect(bar).to_contain_text("Títol · Dos")
    pages.save_draft(web, headings("Tres", "Dos"), president)
    page_checks.expect(409, action)
    slow(page, 1500)
    bar.get_by_role("button", name="Avall").click()
    page.get_by_role("button", name="Publica l'esborrany").click()
    expect(changed).to_be_visible()
    expect(items.first).to_contain_text("Títol · Tres")
    slow(page, 0)
    page.wait_for_load_state("networkidle")
    assert page.evaluate(STATE)[0] == 1 and not PageVersion.objects.filter(page=web).exists()

    # Un 400 no posa el formulari al dia. L'altra persona canvia «Tres»; aquí es desa amb una
    # àncora mal escrita, es corregeix i es torna a desar: és un conflicte, i no es trepitja res.
    text = page.get_by_role("textbox", name="Text", exact=True)
    anchor = page.get_by_label("Àncora (opcional)")
    save = page.get_by_role("button", name="Desa el bloc")
    page.locator("[data-editor-blocs] a", has_text="Tres").click()
    expect(text).to_have_value("Tres")
    pages.save_draft(web, headings("D'una altra persona", "Dos"), president)
    autosave = reverse("administration:website_page_autosave", args=[web.pk])
    for status in (400, 409):  # també si el desat automàtic hi passa entremig
        page_checks.expect(status, action)
        page_checks.expect(status, autosave)
    text.fill("Meu")
    anchor.fill("Amb Majúscules")
    save.click()
    expect(page.locator("[data-errata]")).to_be_focused()
    anchor.fill("")
    save.click()
    expect(changed).to_be_visible()
    expect(text).to_have_value("D'una altra persona")
    assert texts("dues-persones") == ["D'una altra persona", "Dos"]


def test_the_block_form_waits_while_an_action_is_on_its_way(
    page, live_server, transactional_db, page_checks
):
    """Mentre es mou, es copia, es duplica o es tria un altre bloc, el formulari no agafa cap
    lletra: el panell es torna a pintar i el que s'hi hagués escrit es perdria sense cap avís."""
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="durant-accio", title="Inventada")[0]
    pages.save_draft(web, headings("Un", "Dos"), president)
    login_admin(page, live_server.url, president.login)
    path = reverse("administration:website_page_editor", args=[web.pk])
    action = reverse("administration:website_page_editor_action", args=[web.pk])
    page.goto(f"{live_server.url}{path}")
    page.wait_for_load_state()
    text = page.get_by_role("textbox", name="Text", exact=True)
    bar = page.get_by_role("form", name="Accions del bloc triat")
    blocks = page.locator("[data-editor-blocs] a")
    lost = page.locator("[data-avis-connexio]")
    blocks.filter(has_text="Un").click()
    expect(text).to_have_value("Un")

    for name in ("Avall", "Copia", "Duplica", "un altre bloc"):
        before, on_its_way = text.input_value(), hold(page, action, f"{path}?")
        with page.expect_request(lambda r: action in r.url or f"{path}?" in r.url):
            if name == "un altre bloc":
                blocks.filter(has_text="Dos").first.click()
            else:
                bar.get_by_role("button", name=name, exact=True).click()
        text.evaluate("field => field.focus()")
        page.keyboard.type(" PERDUT")
        assert text.input_value() == before, name
        on_its_way[0].continue_()
        # En acabar, s'hi torna a escriure i es desa.
        expect(page.locator('[data-tros="panell"]')).not_to_have_js_property("inert", True)
        if name == "un altre bloc":
            expect(text).to_have_value("Dos")
        text.press("End")
        text.press_sequentially("!")
        page.get_by_role("button", name="Desa el bloc").click()
        expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    assert sorted(texts("durant-accio")) == ["Dos!", "Un!!", "Un!!!"]

    # Sense connexió sí que s'hi pot escriure: es desa abans de fer l'acció que esperava, i el
    # cursor no es mou del camp.
    page_checks.ignore("net::ERR_INTERNET_DISCONNECTED")
    page.context.set_offline(True)
    bar.get_by_role("button", name="Avall", exact=True).click()
    expect(lost).to_be_visible()
    text.press("End")
    text.press_sequentially(" espera")
    page.context.set_offline(False)
    expect(lost).to_be_hidden()
    expect(blocks.nth(1)).to_contain_text("Dos! espera")
    expect(text).to_be_focused()
    page.keyboard.type(" més")
    expect(text).to_have_value("Dos! espera més")


def test_what_is_typed_never_goes_to_another_block_nor_to_a_page_that_is_leaving(
    page, live_server, transactional_db, page_checks
):
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="cap-altre-bloc", title="Inventada")[0]
    pages.save_draft(web, headings("Un", "Dos"), president)
    login_admin(page, live_server.url, president.login)
    path = reverse("administration:website_page_editor", args=[web.pk])
    action = reverse("administration:website_page_editor_action", args=[web.pk])
    page.goto(f"{live_server.url}{path}")
    page.wait_for_load_state()
    text = page.get_by_role("textbox", name="Text", exact=True)
    blocks = page.locator("[data-editor-blocs] a")
    lost = page.locator("[data-avis-connexio]")
    blocks.filter(has_text="Un").click()
    expect(text).to_have_value("Un")

    # Sense connexió es tria «Dos» i es continua escrivint a «Un». Quan torna, el panell és el de
    # «Dos»: el cursor va a la llista, i el que s'escrivia no va a parar a l'altre bloc.
    page_checks.ignore("net::ERR_INTERNET_DISCONNECTED")
    page.context.set_offline(True)
    blocks.filter(has_text="Dos").click()
    expect(lost).to_be_visible()
    text.press("End")
    text.press_sequentially(" espera")
    page.context.set_offline(False)
    expect(text).to_have_value("Dos")
    expect(blocks.filter(has_text="Dos")).to_be_focused()
    page.keyboard.type("x")
    expect(text).to_have_value("Dos")
    assert texts("cap-altre-bloc") == ["Un espera", "Dos"]

    # Un error del servidor en una acció torna a carregar la pàgina: fins que no arriba la nova,
    # el formulari de la vella no agafa cap lletra.
    page.route(f"**{action}", lambda route: route.fulfill(status=500, body="error"), times=1)
    page_checks.expect(500, action)
    reload = hold(page, f"{path}?")
    # Escriu la mateixa pàgina: Playwright esperaria que la càrrega acabés.
    up = page.get_by_role("button", name="Amunt", exact=True).element_handle()
    with page.expect_request(lambda r: f"{path}?" in r.url):
        page.evaluate(
            """([up, field]) => {
              up.click();
              setInterval(() => {
                field.focus();
                if (document.activeElement === field) document.execCommand("insertText", 0, "x");
                sessionStorage.setItem("escrit", field.value);
              }, 20);
            }""",
            [up, text.element_handle()],
        )
    page.wait_for_timeout(400)
    reload[0].continue_()
    page.wait_for_function("document.readyState === 'complete' && sessionStorage.getItem('escrit')")
    assert page.evaluate("sessionStorage.getItem('escrit')") == "Dos"
    expect(page.locator('[data-tros="panell"]')).not_to_have_js_property("inert", True)
    text.press("End")
    text.press_sequentially("!")
    page.get_by_role("button", name="Desa el bloc").click()
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    assert texts("cap-altre-bloc") == ["Un espera", "Dos!"]


def test_what_is_typed_while_saving_stays_and_a_server_error_does_not_take_it(
    page, live_server, transactional_db, page_checks
):
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="mentre-es-desa", title="Inventada")[0]
    pages.save_draft(web, headings("Un", "Dos"), president)
    login_admin(page, live_server.url, president.login)
    action = reverse("administration:website_page_editor_action", args=[web.pk])
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    page.wait_for_load_state()
    items = page.locator("[data-editor-blocs] li")
    text = page.get_by_role("textbox", name="Text", exact=True)
    anchor = page.get_by_label("Àncora (opcional)")
    save = page.get_by_role("button", name="Desa el bloc")
    saved = page.get_by_text("Esborrany desat.")
    page.locator("[data-editor-blocs] a", has_text="Un").click()
    expect(text).to_have_value("Un")
    page.evaluate(MARK)

    # El focus: després de desar es queda al botó i, amb un error, va al resum, que porta al camp.
    text.fill("Primer")
    save.click()
    expect(saved).to_be_visible()
    expect(save).to_be_focused()
    anchor.fill("Amb Majúscules")
    page_checks.expect(400, action)
    # Si el desat automàtic hi passa just ara, també troba l'àncora mal escrita.
    page_checks.expect(400, reverse("administration:website_page_autosave", args=[web.pk]))
    save.click()
    expect(page.locator("[data-errata]")).to_be_focused()
    page.locator("[data-errata] a").click()
    expect(anchor).to_be_focused()
    anchor.fill("")

    # Ctrl+C i Ctrl+V dins d'un camp són del navegador, i amb Maj no són les de l'editor.
    for key in ("c", "v"):
        text.dispatch_event("keydown", {"key": key, "ctrlKey": True, "bubbles": True})
    outside = {"key": "C", "ctrlKey": True, "shiftKey": True, "bubbles": True}
    page.locator("h1").dispatch_event("keydown", outside)

    # El que s'escriu mentre «Desa el bloc» és en camí es queda al camp i es desa després.
    slow(page, 1500)
    text.fill("Segon")
    save.click()
    text.press("End")
    text.press_sequentially(" i més")
    expect(saved).to_be_visible()
    expect(text).to_have_value("Segon i més")
    slow(page, 0)
    save.click()
    expect(items.first).to_contain_text("Títol · Segon i més")  # sense 409: l'empremta nova hi era
    assert texts("mentre-es-desa")[0] == "Segon i més"
    expect(page.get_by_text("Bloc copiat.")).to_have_count(0)  # les dreceres de dins del camp
    expect(page.get_by_role("button", name="Enganxa el bloc copiat")).to_have_count(0)

    # Un error del servidor (o la sessió caducada) no recarrega la pàgina: el text es queda.
    page.route(f"**{action}", lambda route: route.fulfill(status=500, body="error"))
    page_checks.expect(500, action)
    text.fill("Tercer")
    save.click()
    expect(page.get_by_text("No s'ha pogut desar.")).to_be_visible()
    expect(text).to_have_value("Tercer")
    assert page.evaluate(STATE)[0] == 1
    page.unroute(f"**{action}")

    # La resposta es perd després que el servidor hagi desat: el reenviament no és cap conflicte.
    def answer_lost(route):
        route.fetch()
        route.abort()

    page.route(f"**{action}", answer_lost, times=1)
    page_checks.ignore("ERR_FAILED")
    text.fill("Quart")
    save.click()
    expect(page.get_by_text("S'ha perdut la connexió.")).to_be_visible()
    page.evaluate("window.dispatchEvent(new Event('online'))")  # o al desat automàtic següent
    expect(saved).to_be_visible()
    expect(page.get_by_text("S'ha perdut la connexió.")).to_be_hidden()
    assert texts("mentre-es-desa")[0] == "Quart" and page.evaluate(STATE)[0] == 1
    text.fill("Cinquè")
    save.click()
    expect(items.first).to_contain_text("Títol · Cinquè")  # el bloc es continua podent desar


# La segona revisió (27/12/2026): el «Publica» que espera quan algú altre ha desat, el desat que el
# servidor no vol i el bloc que ja no hi és.


def test_a_waiting_publish_is_not_sent_in_silence_and_what_is_typed_stays(
    page, live_server, transactional_db, review, page_checks
):
    from apps.website.models import PageVersion

    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="mentre-publica", title="Inventada")[0]
    pages.save_draft(web, headings("Un", "Dos", "Tres"), president)
    login_admin(page, live_server.url, president.login)
    action = reverse("administration:website_page_editor_action", args=[web.pk])
    autosave = reverse("administration:website_page_autosave", args=[web.pk])
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    page.wait_for_load_state()
    items = page.locator("[data-editor-blocs] li")
    text = page.get_by_role("textbox", name="Text", exact=True)
    anchor = page.get_by_label("Àncora (opcional)")
    save = page.get_by_role("button", name="Desa el bloc")
    unsent = page.get_by_text("no s'ha enviat")
    state = page.locator("[data-desat-estat]")
    page.locator("[data-editor-blocs] a", has_text="Un").click()
    expect(text).to_have_value("Un")
    expect(unsent).to_be_hidden()
    page.evaluate(MARK)

    def tick():
        page.evaluate("window.dispatchEvent(new Event('online'))")  # com l'interval del desat

    # Una altra persona canvia un altre bloc. «Desa el bloc» es desa, però el «Publica» clicat
    # mentrestant no surt (publicaria el canvi de l'altra sense haver-lo vist), i es diu.
    pages.save_draft(web, headings("Un", "D'una altra persona", "Tres"), president)
    slow(page, 1500)
    text.fill("Primer")
    save.click()
    page.get_by_role("button", name="Publica l'esborrany").click()
    expect(unsent).to_be_visible()
    expect(items.nth(1)).to_contain_text("D'una altra persona")
    slow(page, 0)
    page.wait_for_load_state("networkidle")
    assert page.evaluate(STATE)[0] == 1 and not PageVersion.objects.filter(page=web).exists()
    assert texts("mentre-publica") == ["Primer", "D'una altra persona", "Tres"]
    review("editor-no-enviat")

    # Un 400 mentre s'escrivia: el panell no es torna a pintar i l'error es diu al costat del botó.
    for path in (action, autosave):
        page_checks.expect(400, path)
    slow(page, 1500)
    anchor.fill("Amb Majúscules")
    save.click()
    text.fill("Segon")
    expect(state).to_contain_text("només pot tenir lletres minúscules")
    expect(unsent).to_be_hidden()  # només surt quan hi havia un formulari esperant
    slow(page, 0)
    assert text.input_value() == "Segon" and anchor.input_value() == "Amb Majúscules"
    # El desat automàtic tampoc no passa (400): no es repeteix tot sol, però el text continua
    # comptant com a no desat, i triar un altre bloc no se l'emporta.
    refused = lambda r: r.url.endswith(autosave) and r.status == 400  # noqa: E731
    with page.expect_response(refused):
        tick()
    with page.expect_request(lambda r: r.url.endswith(autosave)) as poll:
        tick()
    assert 'name="index"' not in (poll.value.post_data or "")
    with page.expect_response(refused):
        page.locator("[data-editor-blocs] a", has_text="Tres").click()
    expect(items.first).to_have_attribute("aria-current", "true")
    assert text.input_value() == "Segon" and page.evaluate(STATE)[0] == 1
    # Un error del servidor a «Desa el bloc» no és cap rebuig: el desat automàtic hi torna.
    page.route(f"**{action}", lambda route: route.fulfill(status=500, body="error"))
    page_checks.expect(500, action)
    save.click()
    expect(state).to_contain_text("No s'ha pogut desar.")
    page.unroute(f"**{action}")
    with page.expect_request(lambda r: r.url.endswith(autosave)) as again:
        tick()
    assert 'name="index"' in again.value.post_data
    anchor.fill("")
    save.click()
    expect(items.first).to_contain_text("Títol · Segon")

    # El bloc ja no hi és (una altra persona l'ha tret): no es desa, i el text es queda a la
    # pantalla en lloc de desaparèixer amb el panell.
    page.locator("[data-editor-blocs] a", has_text="Tres").click()
    expect(text).to_have_value("Tres")
    pages.save_draft(web, headings("Segon", "D'una altra persona"), president)
    for path in (action, autosave):
        page_checks.expect(409, path)
    text.fill("Tres, que ja no hi és")
    save.click()
    expect(page.locator('[data-tros="missatges"]')).to_contain_text("Aquest bloc ja no hi és")
    expect(items).to_have_count(2)
    assert text.input_value() == "Tres, que ja no hi és" and page.evaluate(STATE)[0] == 1
    assert texts("mentre-publica") == ["Segon", "D'una altra persona"]
    review("editor-bloc-que-ja-no-hi-es")


def test_after_a_conflict_what_is_typed_does_not_go_to_another_block(
    page, live_server, transactional_db, page_checks, review
):
    """Una altra persona afegeix un bloc a dalt i aquí es prem Retorn al camp d'«Un»: el panell
    passa a ser el del bloc que ara té aquell número, i el cursor no s'hi queda."""
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="conflicte", title="Inventada")[0]
    pages.save_draft(web, headings("Un", "Dos"), president)
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    page.wait_for_load_state()
    text = page.get_by_role("textbox", name="Text", exact=True)
    undo = page.get_by_role("button", name="Desfés")
    page.locator("[data-editor-blocs] a", has_text="Un").click()
    expect(text).to_have_value("Un")
    text.fill("Primer")
    text.press("Enter")
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()
    expect(text).to_be_focused()  # sense cap conflicte, el cursor es queda on era
    expect(undo).to_be_enabled()

    pages.save_draft(web, headings("Zero", "Primer", "Dos"), president)
    page_checks.expect(409, reverse("administration:website_page_editor_action", args=[web.pk]))
    text.fill("Primer canviat")
    text.press("Enter")
    expect(page.get_by_text("L'esborrany ha canviat mentrestant")).to_be_visible()
    expect(text).to_have_value("Zero")
    expect(page.locator("[data-editor-blocs] [aria-current] a")).to_be_focused()
    page.keyboard.type(" i mig")
    assert text.input_value() == "Zero"
    # I «Desfés» s'ha apagat, amb l'avís: tornaria la pàgina a com era sense «Zero».
    expect(page.get_by_text("S'ha buidat l'historial")).to_be_visible()
    expect(undo).to_be_disabled()
    review("editor-historial-buidat")
    page.evaluate("window.dispatchEvent(new Event('online'))")  # com l'interval del desat
    page.wait_for_load_state("networkidle")
    assert texts("conflicte") == ["Zero", "Primer", "Dos"]
