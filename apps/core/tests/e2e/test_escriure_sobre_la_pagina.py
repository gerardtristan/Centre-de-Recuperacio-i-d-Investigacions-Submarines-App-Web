"""ENC-159 (decisió 134, lot J), al navegador: els textos del bloc triat s'escriuen sobre la vista
prèvia. Obrir-los no en canvia res (amb tots els textos de les pàgines inicials), el que no es toca
es desa igual, del Word només en queda el format permès, els accents i la composició no es tallen, i
sense la peça el formulari fa el mateix. Pantalles a 1280, 390 i 320 px. Dades inventades."""

import json
import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Setting
from apps.website import initial_pages, pages
from apps.website.models import PageDraft

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
BODY = "Primer *paràgraf*,\nen dues línies.\n\nSegon text.\n\n* Un\n* Dos\n"


@pytest.fixture(autouse=True)
def _closed_before_the_cleanup(page, transactional_db):
    """El desat automàtic envia peticions tot sol: la pàgina es tanca abans de la neteja. I cada
    clic en un altre bloc en fa dues, amb més marge que els 5 s per defecte."""
    expect.set_options(timeout=20000)
    yield
    expect.set_options(timeout=5000)
    page.close()


@pytest.fixture
def editing(page, live_server, transactional_db):
    """Obre l'editor d'una pàgina amb aquests blocs. El desat automàtic, cada `seconds`."""
    president = make_admin("presidencia.prova", "president")

    def start(blocks, seconds=600):
        Setting.objects.filter(key="website.autosave_seconds").update(initial_value=seconds)
        web = pages.save_page(None, actor=president, slug="escriure", title="Inventada")[0]
        pages.save_draft(web, blocks, president)
        login_admin(page, live_server.url, president.login)
        path = reverse("administration:website_page_editor", args=[web.pk])
        page.goto(f"{live_server.url}{path}")
        page.wait_for_load_state()
        return page.frame_locator("[data-vista-previa]")

    return start


def stored(index=0):
    return PageDraft.objects.get(page__slug="escriure").blocks[index]


def choose(page, index):
    page.locator(f"[data-editor-blocs] [data-index='{index}'] a").click()
    expect(page.locator(f"[data-editor-blocs] [data-index='{index}']")).to_have_attribute(
        "aria-current", "true"
    )


def save(page):
    page.get_by_role("button", name="Desa el bloc").click()
    expect(page.get_by_text("Esborrany desat.")).to_be_visible()


def paste(text, html):
    """Enganxa com ho fa el navegador, amb el text i l'HTML del porta-retalls."""
    text.evaluate(
        """(node, html) => {
            const data = new DataTransfer();
            data.setData("text/html", html);
            data.setData("text/plain", "text pla");
            node.dispatchEvent(new ClipboardEvent("paste",
                { clipboardData: data, bubbles: true, cancelable: true }));
        }""",
        html,
    )


def test_criterion_1_opening_the_texts_of_the_initial_pages_changes_nothing(page, editing):
    def bodies(value):
        if isinstance(value, dict):
            for key, inner in value.items():
                yield from [inner] if key in ("body", "answer") else bodies(inner)
        elif isinstance(value, list):
            for inner in value:
                yield from bodies(inner)

    found = list(bodies(json.loads(initial_pages.DATA.read_text(encoding="utf-8"))))
    blocks = [{"kind": "text", "body": body} for body in found] + [{"kind": "text", "body": BODY}]
    assert len(blocks) > 50
    preview = editing(blocks)
    for index, block in enumerate(blocks):
        choose(page, index)
        text = preview.locator(f"[data-bloc='{index}'] [role=textbox]")
        expect(text).to_have_count(1)  # el que es veu i el que hi ha al formulari coincideixen
        expect(page.locator("[name=body]")).to_have_value(block["body"])
    # Desar l'últim, obert i sense tocar: ni un caràcter diferent.
    save(page)
    assert stored(len(blocks) - 1) == blocks[-1]
    # Escriure al final d'un text llarg només canvia aquell tros: la resta, com era.
    longest = max(range(len(found)), key=lambda i: len(found[i]))
    choose(page, longest)
    text = preview.locator(f"[data-bloc='{longest}'] [role=textbox]")
    text.press("Control+End")
    page.keyboard.type(" Afegit.")
    head, _blank, tail = found[longest].rstrip().rpartition("\n\n")
    value = page.locator("[name=body]").input_value()
    assert value.startswith(head) and value.endswith("Afegit.") and len(tail) < len(value)


def test_writing_formatting_and_saving(page, editing, review):
    preview = editing([{"kind": "heading", "text": "Títol", "level": 2},
                       {"kind": "text", "body": BODY}], seconds=2)  # fmt: skip
    text = preview.get_by_role("textbox", name="Text")
    status = page.locator("[data-desat-estat]")
    page.locator("[data-probador-dispositius]").get_by_text("Mòbil").click()  # es llegeix millor
    # Un sol clic al text tria el bloc i hi deixa el cursor; la vista prèvia no es torna a pintar
    # mentre s'hi escriu, i el que no es toca es desa igual (els asteriscos de la llista també).
    preview.get_by_text("Segon text.").click()
    expect(text).to_be_focused()
    page.keyboard.press("End")
    page.keyboard.type(" L'aigua és col·lectiva: preu 2*3 [nota]")
    expect(page.locator("[name=body]")).to_have_value(
        "Primer *paràgraf*,\nen dues línies.\n\n"
        "Segon text. L'aigua és col·lectiva: preu 2\\*3 [nota]\n\n* Un\n* Dos\n"
    )
    expect(status).to_have_text("Desat.", timeout=15000)
    expect(text).to_be_focused()
    page.keyboard.type("!")
    expect(preview.get_by_text("preu 2*3 [nota]!")).to_be_visible()
    review("escriure-sobre-la-pagina")

    # Negreta amb el teclat, i Ctrl+Z desfà el que s'ha escrit aquí, no l'última acció de l'editor.
    page.keyboard.press("Control+b")
    page.keyboard.type(" fort")
    page.keyboard.press("Control+b")
    expect(page.locator("[name=body]")).to_have_value(
        "Primer *paràgraf*,\nen dues línies.\n\nSegon text. L'aigua és col·lectiva: "
        "preu 2\\*3 [nota]! **fort**\n\n* Un\n* Dos\n"
    )
    page.keyboard.press("Control+z")
    expect(preview.locator("strong")).to_have_count(0)
    expect(text).to_be_focused()

    # Retorn dins la llista fa un element més. La llista tocada s'escriu amb guions.
    preview.get_by_text("Dos", exact=True).click()
    page.keyboard.press("End")
    page.keyboard.press("Enter")
    page.keyboard.type("Tres")
    expect(page.locator("[name=body]")).to_have_value(
        "Primer *paràgraf*,\nen dues línies.\n\n"
        "Segon text. L'aigua és col·lectiva: preu 2\\*3 [nota]!\n\n- Un\n- Dos\n- Tres"
    )
    # Clicar un altre bloc ho desa i el tria.
    preview.locator("[data-bloc='0']").click()
    expect(page.get_by_role("textbox", name="Text", exact=True)).to_have_value("Títol")
    assert stored(1)["body"].endswith("- Un\n- Dos\n- Tres")
    expect(preview.locator("[data-bloc='1'] li")).to_have_count(3)
    expect(preview.locator("[data-bloc='1'] [role=textbox]")).to_have_count(0)


def test_the_form_and_the_page_never_overwrite_each_other(page, editing):
    """El que s'escriu al formulari no es perd si tot seguit es clica i s'escriu a la pàgina."""
    preview = editing([{"kind": "text", "body": "Un."}])
    choose(page, 0)
    body = page.locator("[name=body]")
    expect(preview.locator("[role=textbox]")).to_have_attribute("contenteditable", "true")
    body.fill("Un, des del formulari.")
    expect(preview.locator("[data-bloc='0'] [role=textbox]")).to_have_attribute(
        "contenteditable", "false"
    )
    # El desat ja ha tornat, però el panell nou no: encara no s'hi pot escriure (es perdria).
    held = []
    page.route(re.compile(r"bloc=0"), lambda route: held.append(route))
    preview.get_by_text("Un.").click()
    expect(preview.get_by_text("Un, des del formulari.")).to_be_visible()
    page.wait_for_timeout(300)
    expect(preview.locator("[contenteditable=true]")).to_have_count(0)
    held[0].continue_()
    text = preview.get_by_text("Un, des del formulari.")
    expect(text).to_be_visible()
    expect(preview.locator("[role=textbox]")).to_be_focused()
    page.keyboard.press("End")
    page.keyboard.type(" I des de la pàgina.")
    expect(body).to_have_value("Un, des del formulari. I des de la pàgina.")
    save(page)
    assert stored()["body"] == "Un, des del formulari. I des de la pàgina."


def test_from_one_text_to_the_next_the_cursor_goes_where_it_was_clicked(page, editing):
    """Clicar un altre text desa el d'abans, i el cursor no hi torna."""
    preview = editing([{"kind": "text", "body": "Un."}, {"kind": "text", "body": "Dos."}])
    preview.get_by_text("Un.").click()
    expect(preview.locator("[data-bloc='0'] [role=textbox]")).to_be_focused()
    page.keyboard.type(" U")
    preview.get_by_text("Dos.").click()
    expect(preview.locator("[data-bloc='1'] [role=textbox]")).to_be_focused()
    page.keyboard.type(" D")
    save(page)
    assert [stored(0)["body"], stored(1)["body"]] == ["Un. U", "Dos. D"]


@pytest.mark.parametrize("action", ["Avall", "Copia", "Duplica", "tria"])
def test_what_is_typed_with_an_action_on_its_way_is_never_lost(page, editing, action):
    """Amb la resposta d'una acció en camí no s'escriu a la pàgina (el panell es repintarà); quan
    arriba, sí. El que es veu a la pàgina és sempre el que es desa."""
    preview = editing([{"kind": "text", "body": "Un."}, {"kind": "text", "body": "Dos."}])
    first = preview.get_by_text("Un.").first
    first.click()
    expect(preview.locator("[role=textbox]")).to_be_focused()
    page.keyboard.type(" Abans.")
    held, free = [], []
    page.route(
        re.compile(r"/accio/|bloc=1"),
        lambda route: route.continue_() if free else held.append(route),
    )
    if action == "tria":
        page.locator("[data-editor-blocs] [data-index='1'] a").click()
    else:
        page.locator("[data-tros=barra]").get_by_role("button", name=action).click()
    first.click()
    page.keyboard.type(" En camí.")
    while not held:
        page.wait_for_timeout(50)
    first.click()
    page.keyboard.type(" En camí.")
    free.append(True)
    for route in held:
        route.continue_()
    expect(preview.locator("[contenteditable=true]")).to_have_count(1)
    first.click()
    expect(preview.locator("[role=textbox]", has_text="Un.")).to_be_focused()
    page.keyboard.press("End")
    page.keyboard.type(" Després.")
    save(page)
    seen = [" ".join(t.split()) for t in preview.locator(".bloc-prosa").all_inner_texts()]
    blocks = PageDraft.objects.get(page__slug="escriure").blocks
    assert seen == [block["body"] for block in blocks]
    assert "Un. Abans. Després." in seen


def test_a_hostile_paste_creates_no_other_element(page, editing):
    """`data-pm-slice` porta atributs de ProseMirror que no han passat per l'esquema."""
    preview = editing([{"kind": "text", "body": "Abans"}])
    preview.get_by_text("Abans").click()
    text = preview.locator("[role=textbox]")
    expect(text).to_be_focused()
    page.keyboard.press("Control+a")
    context = json.dumps(["heading", {"level": "ttp://www.w3.org/1999/xhtml script"}])
    context = context.replace('"', "&quot;")
    paste(text, f'<span data-pm-slice="0 0 {context}">window.dolent=1</span>')
    expect(text).to_contain_text("window.dolent=1")
    assert text.evaluate("node => node.querySelectorAll('script').length") == 0
    save(page)
    assert stored()["body"] == "window.dolent=1"


def test_criterion_2_pasting_from_word_only_leaves_the_allowed_format(page, editing, page_checks):
    # Els estils i els `onerror` del que s'enganxa no s'apliquen: el navegador ho diu a la consola.
    page_checks.ignore("Content Security Policy")
    preview = editing([{"kind": "text", "body": "Abans"}])
    preview.get_by_text("Abans").click()
    text = preview.locator("[role=textbox]")
    expect(text).to_be_focused()
    page.keyboard.press("Control+a")
    paste(
        text,
        """<html xmlns:o="urn:schemas-microsoft-com:office:office"><head><style>
        p.MsoNormal { color: red }</style><script>window.dolent = 1</script></head><body lang=CA>
        <!--StartFragment-->
        <h1 style='color:#2F5496'><span style='font-family:"Calibri Light"'>Sortida</span></h1>
        <p class=MsoNormal style='margin:0;text-align:center'><b><span style='color:red'>Dia
        1</span></b> amb <i>l·l</i>, <span style='font-weight:700'>gruix</span> i <u>ratlla</u> <a href="https://exemple.cat/a">bo</a>
        <a href="javascript:window.dolent=1">dolent</a> <a href="file:///C:/x.docx">local</a>
        <img src="x" onerror="window.dolent=1"><o:p>&nbsp;</o:p></p>
        <p class=MsoListParagraphCxSpFirst style='mso-list:l0 level1 lfo1'><![if !supportLists]>
        <span style='mso-list:Ignore'>·<span style='font:7.0pt "Times New Roman"'>&nbsp;&nbsp;
        </span></span><![endif]>Aletes</p>
        <p class=MsoListParagraphCxSpLast style='mso-list:l0 level1 lfo1'><span
        style='mso-list:Ignore'>·<span>&nbsp;</span></span>Tub</p>
        <table><tr><td style='background:yellow'><p class=MsoNormal>Cel·la</p></td></tr></table>
        <!--EndFragment--></body></html>""",
    )
    body = page.locator("[name=body]")
    expect(body).to_have_value(
        "## Sortida\n\n**Dia 1** amb *l·l*, **gruix** i ratlla "
        "[bo](https://exemple.cat/a) dolent local\n\n"
        "- Aletes\n- Tub\n\nCel·la"
    )
    save(page)
    html = preview.locator("[data-bloc='0'] .bloc-prosa").inner_html()
    for word in ("style", "Mso", "javascript", "<img", "<table", "<span", "color"):
        assert word not in html
    assert (
        page.evaluate("document.querySelector('[data-vista-previa]').contentWindow.dolent") is None
    )


def test_criterion_4_a_composition_is_not_cut_by_the_autosave(page, editing):
    """Els accents i el teclat del mòbil escriuen «componen» la lletra: mentre dura, no es desa ni
    es torna a pintar; en acabar, sí."""
    preview = editing([{"kind": "text", "body": "Cap"}], seconds=1)
    preview.get_by_text("Cap").click()
    expect(preview.locator("[role=textbox]")).to_be_focused()
    page.keyboard.press("End")
    sent = []
    page.on("request", lambda r: sent.append(r.post_data or "") if r.method == "POST" else None)
    keyboard = page.context.new_cdp_session(page)
    keyboard.send("Input.imeSetComposition", {"text": "`", "selectionStart": 1, "selectionEnd": 1})
    keyboard.send("Input.imeSetComposition", {"text": "à", "selectionStart": 1, "selectionEnd": 1})
    page.wait_for_timeout(2500)  # més de dos desats automàtics
    assert not [data for data in sent if 'name="index"' in data or "index=" in data]
    keyboard.send("Input.insertText", {"text": "àl·là"})
    expect(page.locator("[name=body]")).to_have_value("Capàl·là")
    expect(page.locator("[data-desat-estat]")).to_have_text("Desat.", timeout=15000)
    expect(preview.locator("[role=textbox]")).to_be_focused()
    page.keyboard.type(" ç, ü i €")
    expect(page.locator("[data-desat-estat]")).to_have_text("Desat.", timeout=15000)
    save(page)
    assert stored()["body"] == "Capàl·là ç, ü i €"


def test_criterion_6_without_the_piece_the_form_still_works(page, editing, page_checks):
    page.route("**/vendor/prosemirror/prosemirror*.js", lambda route: route.abort())
    page_checks.ignore("ERR_FAILED", "prosemirror")
    preview = editing([{"kind": "text", "body": "Abans"}, {"kind": "text", "body": "Altre"}])
    preview.get_by_text("Altre").click()
    body = page.locator("[name=body]")
    expect(body).to_have_value("Altre")
    expect(preview.locator("[role=textbox]")).to_have_count(0)
    body.fill("Des del formulari")
    save(page)
    expect(preview.get_by_text("Des del formulari")).to_be_visible()
    assert stored(1)["body"] == "Des del formulari"
