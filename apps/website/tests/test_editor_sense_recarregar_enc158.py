"""ENC-158 (decisió 134, lot J): triar i moure un bloc sense recarregar. A una petició
d'`editor-web.js` (capçalera «X-Editor»), el servidor torna només els trossos de l'editor i els
blocs de la vista prèvia que han canviat. Criteris 1 a 7 (el 6, al navegador). Només dades
inventades."""

import re

import pytest
from django.test import Client
from django.urls import reverse

from apps.core.icones import NAMES
from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import editor, editor_live, pages, review
from apps.website.editor_forms import KINDS, NAME_MAX, BlockForm, icon, summary
from apps.website.models import PageDraft
from apps.website.tests.test_blocks_106 import VALID, block

pytestmark = pytest.mark.django_db
R = Role.Code
H1, H2, H3 = (block("heading", text=t) for t in ("Un", "Dos", "Tres"))
SCRIPT = {"X-Editor": "1"}


@pytest.fixture
def president(make_admin):  # noqa: F811
    return make_admin(R.PRESIDENT)


@pytest.fixture
def page(president):
    page = pages.save_page(None, actor=president, slug="sense-recarregar", title="Inventada")[0]
    pages.save_draft(page, [H1, H2, H3], president)
    return page


def url(page, name="editor"):
    return reverse(f"administration:website_page_{name}", args=[page.pk])


def act(client, page, **data):
    """Una acció com la fa `editor-web.js`: amb la revisió (i l'empremta) que té la pantalla."""
    blocks, revision = pages.draft_state(page)
    data = {"revision": str(revision), **data}
    if data.get("action") == "update":
        data.setdefault("base", editor.fingerprint(blocks[int(data["index"])]))
    return client.post(url(page, "editor_action"), data, headers=SCRIPT)


def draft(page):
    return PageDraft.objects.get(page=page).blocks


def preview(html: str) -> str:
    """El que la resposta porta per a la vista prèvia."""
    return html.split("<template data-previa>")[1].split("</template>")[0]


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ([H1, H2, H3], [H2, H1, H3], [1, 0, 2]),  # moure
        ([H1, H2], [H1, H1, H2], [0, None, 1]),  # duplicar: el nou es pinta
        ([H1, H2, H3], [H1, H3], [0, 2]),  # treure
        ([H1, H2], [H1, H3], [0, None]),  # canviar
        ([], [H1, H2], [None, None]),  # la pantalla no tenia res de bo: tots
    ],
)
def test_each_block_comes_from_where_it_was_or_is_new(before, after, expected):
    assert editor.origins(before, after) == expected


def test_criterion_1_choosing_a_block_returns_the_pieces_and_not_the_page(page, president):
    client = admin_client(president)
    revision = pages.draft_state(page)[1]
    response = client.get(url(page) + "?bloc=1", headers=SCRIPT)
    html = response.content.decode()
    assert response.status_code == 200 and "<html" not in html
    assert 'data-triat="1"' in html and f'data-revision="{revision}"' in html
    assert 'value="Dos"' in html and 'value="Tres"' not in html  # el formulari del bloc triat
    assert "data-previa" not in html  # la vista prèvia no es toca: no canvia de posició
    assert pages.draft_state(page)[1] == revision  # triar no desa res
    # Sense la capçalera (sense JavaScript, o en tornar a carregar), la pàgina sencera.
    assert "<html" in client.get(url(page) + "?bloc=1").content.decode()


def test_the_server_returns_only_the_block_that_changed(page, president):
    client = admin_client(president)
    response = act(client, page, action="update", index="1", text="Canviat", level="2")
    html = response.content.decode()
    assert response.status_code == 200 and "<html" not in html
    sent = preview(html)
    assert "Canviat" in sent and "Un" not in sent and "Tres" not in sent
    assert re.findall(r'data-num="(\d)"(?: data-de="(\d)")?', sent) == [
        ("0", "0"), ("1", ""), ("2", "2")
    ]  # fmt: skip
    # Moure no pinta res: els blocs que la vista prèvia ja té només canvien de lloc.
    moved = preview(act(client, page, action="down", index="0").content.decode())
    assert re.findall(r'data-num="(\d)" data-de="(\d)"', moved) == [
        ("0", "1"), ("1", "0"), ("2", "2")
    ]  # fmt: skip
    assert "Canviat" not in moved
    assert 'data-triat="1"' in act(client, page, action="duplicate", index="0").content.decode()
    # Sense JavaScript, les mateixes accions continuen recarregant la pàgina.
    revision = str(pages.draft_state(page)[1])
    plain = client.post(url(page, "editor_action"),
                        {"action": "up", "index": "1", "revision": revision})  # fmt: skip
    assert plain.status_code == 302 and plain["Location"].endswith("?bloc=0")


def test_the_autosave_returns_only_the_saved_block_and_its_name(page, president):
    client = admin_client(president)
    data = {"index": "2", "base": editor.fingerprint(H3), "text": "Tres i mig", "level": "2",
            "revision": str(pages.draft_state(page)[1])}  # fmt: skip
    saved = client.post(url(page, "autosave"), data).json()
    assert saved["name"] == "Títol · Tres i mig"
    assert "Tres i mig" in saved["previa"] and "Dos" not in saved["previa"]
    assert saved["previa"].count("data-de=") == 2
    # Si algú altre havia desat abans, la pantalla no ho sap: rep la vista prèvia sencera.
    pages.save_draft(page, [H1, *draft(page)], president)
    stale = client.post(url(page, "autosave"), {**data, "index": "3", "base": saved["base"],
                                                "text": "Quatre"}).json()  # fmt: skip
    assert stale["revision"] is None and "data-de=" not in stale["previa"]


@pytest.mark.parametrize(
    "data",
    [
        {"action": "add", "index": "0", "kind": "divider"},
        {"action": "up", "index": "1"},
        {"action": "down", "index": "1"},
        {"action": "duplicate", "index": "0"},
        {"action": "hide", "index": "2"},
        {"action": "remove", "index": "1"},
        {"action": "reorder", "order": "2,0,1"},
        {"action": "update", "index": "0", "text": "Canviat", "level": "3"},
        {"autosave": True},
    ],
)
def test_criterion_2_undo_and_redo_work_with_each_action(page, president, data):
    client = admin_client(president)
    before = draft(page)
    if data.get("autosave"):  # el que s'escriu i es desa sol també es desfà
        typed = {"index": "0", "base": editor.fingerprint(H1), "text": "Escrit", "level": "2"}
        assert client.post(url(page, "autosave"), typed).status_code == 200
    else:
        assert act(client, page, **data).status_code == 200
    after = draft(page)
    assert after != before
    undone = act(client, page, action="undo").content.decode()
    assert draft(page) == before
    assert re.search(r'id="editor-desfes"[^>]* disabled', undone)
    assert not re.search(r'id="editor-refes"[^>]* disabled', undone)
    assert "data-de=" in preview(undone)  # i la vista prèvia rep el canvi, sense recarregar
    redone = act(client, page, action="redo").content.decode()
    assert draft(page) == after
    assert re.search(r'id="editor-refes"[^>]* disabled', redone)


def test_criterion_3_the_second_person_gets_the_notice_and_overwrites_nothing(
    page,
    president,
    make_admin,  # noqa: F811
):
    first, second = admin_client(president), admin_client(make_admin(R.ADMINISTRATOR))
    first.get(url(page))
    opened = second.get(url(page)).content.decode()
    assert "data-avis-edicio>" in opened and president.login in opened  # l'avís d'ara, visible
    seen = str(pages.draft_state(page)[1])
    act(first, page, action="remove", index="0")
    saved, current = pages.draft_state(page)
    for data in ({"action": "remove", "index": "0"}, {"action": "duplicate", "index": "1"},
                 {"action": "reorder", "order": "1,0"}):  # fmt: skip
        response = second.post(url(page, "editor_action"), {**data, "revision": seen},
                               headers=SCRIPT)  # fmt: skip
        html = response.content.decode()
        assert response.status_code == 409 and "esborrany ha canviat mentrestant" in html
        assert draft(page) == saved  # no trepitja res
        # La pantalla queda al dia sense recarregar: la revisió, la llista i tots els blocs.
        assert f'data-revision="{current}"' in html and "data-de=" not in preview(html)
        assert preview(html).count("data-num=") == len(saved) == html.count("<li data-index=")
    # El formulari que tenia obert sobre un bloc que l'altre ha mogut tampoc no es desa.
    typed = {"action": "update", "index": "0", "base": editor.fingerprint(H1), "text": "Meu",
             "level": "2", "revision": seen}  # fmt: skip
    response = second.post(url(page, "editor_action"), typed, headers=SCRIPT)
    assert "esborrany ha canviat mentrestant" in response.content.decode() and draft(page) == saved


def test_the_bar_is_of_the_chosen_block_and_the_list_marks_it(page, president):
    html = admin_client(president).get(url(page) + "?bloc=0").content.decode()
    row = html.split('<li data-index="0"')[1].split("</li>")[0]
    assert 'aria-current="true"' in row and "<strong data-nom>Títol · Un</strong>" in row
    bar = html.split('data-tros="barra"')[1].split("</form>")[0]
    assert "<strong data-nom-triat>Títol · Un</strong>" in bar
    assert [v for v in ("up", "down", "duplicate", "hide", "remove") if f'value="{v}"' in bar] == [
        "down", "duplicate", "hide", "remove"
    ]  # fmt: skip
    # Sense cap bloc triat, ni barra ni panell.
    empty = admin_client(president).get(url(page)).content.decode()
    assert re.search(r'data-tros="barra"[^>]* hidden', empty)
    assert re.search(r'data-tros="panell"[^>]* hidden', empty)


def test_the_reviewer_comes_back_with_each_action(page, president):
    """El revisor i «Publica» són un tros més: no es queden amb el que hi havia en obrir."""
    client = admin_client(president)
    assert "nivell 3 abans" not in client.get(url(page)).content.decode()
    html = act(client, page, action="update", index="0", text="Un", level="3").content.decode()
    assert 'data-tros="publicar"' in html and "nivell 3 abans" in html


def test_criterion_4_names_are_short_without_markdown_or_emojis():
    text = "**Sortides** 🤿 [al mar](https://exemple.cat) 1️⃣ " + "i molt més text " * 5
    name = summary({"kind": "heading", "text": text})
    assert name.startswith("Títol · Sortides al mar 1 i molt més")
    assert len(name) == NAME_MAX == 40 and name.endswith("…")
    assert not set("*_`#[]🤿\ufe0f\u20e3") & set(name) and "exemple.cat" not in name
    shared = summary({"kind": "shared"}, "Peu 👣 de **totes** les pàgines de la web del club")
    assert shared == "Bloc compartit · Peu de totes les pàgin…"
    assert summary({"kind": "divider"}) == "Separador"
    for kind in VALID:
        long = {k: f"{v} 🐟 `llarg` " * 9 if isinstance(v, str) else v
                for k, v in block(kind).items() if k != "kind"}  # fmt: skip
        name = summary({"kind": kind, **long})
        assert len(name) <= NAME_MAX and name.startswith(str(KINDS[kind])) and "🐟" not in name
    assert {icon(kind) for kind in KINDS} <= set(NAMES)  # totes són al joc d'icones


def test_the_list_shows_icon_and_short_name(page, president):
    pages.save_draft(page, [block("heading", text="Un títol 🌊 " + "llarg " * 12), H2], president)
    html = admin_client(president).get(url(page) + "?bloc=0", headers=SCRIPT).content.decode()
    row = html.split('<li data-index="0"')[1].split("</li>")[0]
    assert "icones.svg#heading" in row and "🌊" not in row
    assert len(re.search(r"<strong data-nom>(.*?)</strong>", row).group(1)) == NAME_MAX


def test_the_panel_splits_each_form_in_content_and_look():
    content, look = BlockForm("quote", block=block("quote")).tabs()
    assert (str(content[0]), [f.name for f in content[1]]) == ("Contingut", ["text", "attribution"])
    assert (str(look[0]), [f.name for f in look[1]]) == ("Aspecte", ["background"])
    for kind in VALID:
        form = BlockForm(kind, block=block(kind))
        content, look = (fields for _label, fields in form.tabs())
        assert sorted(f.name for f in content + look) == sorted(form.fields)  # cap camp es perd
        assert "source" not in [f.name for f in look]  # d'on surt el vídeo és contingut


def test_criterion_5_a_block_is_copied_and_pasted_also_in_another_page(page, president):
    client = admin_client(president)
    other = pages.save_page(None, actor=president, slug="una-altra", title="Una altra")[0]
    pages.save_draft(other, [H3], president)
    pages.save_draft(page, [H1, {**H2, "anchor": "dos"}, H3], president)
    before = pages.draft_state(page)
    assert 'value="paste"' not in client.get(url(page), headers=SCRIPT).content.decode()
    html = act(client, page, action="copy", index="1").content.decode()
    assert "Bloc copiat" in html and 'value="paste"' in html and 'data-triat="1"' in html
    assert pages.draft_state(page) == before  # copiar no desa res
    # En una altra pàgina: després del bloc triat, sense l'àncora, i es pot desfer.
    html = act(client, other, action="paste", index="0").content.decode()
    assert draft(other) == [H3, H2] and 'data-triat="1"' in html
    assert re.findall(r'data-num="(\d)"(?: data-de="(\d)")?', preview(html)) == [
        ("0", "0"), ("1", "")
    ]  # fmt: skip
    act(client, other, action="undo")
    assert draft(other) == [H3]
    # I a la mateixa, tantes vegades com calgui.
    act(client, page, action="paste", index="2")
    assert draft(page)[3] == H2


def test_criterion_5_the_server_validates_again_what_is_pasted(page, president):
    client = admin_client(president)
    form = block("contact_form")
    pages.save_draft(page, [H1, form], president)
    act(client, page, action="copy", index="1")
    # La pàgina no admet el bloc: el formulari de contacte és apagat a «Ajustos».
    Setting.objects.filter(key="website.contact_enabled").update(initial_value=False)
    response = act(client, page, action="paste", index="0")
    assert "no es pot fer" in response.content.decode() and draft(page) == [H1, form]
    # Un bloc que no és del catàleg tancat (la sessió no és de fiar) no es desa mai.
    session = client.session
    session["website.editor.clipboard"] = {"kind": "heading", "text": "Un", "color": "#f00"}
    session.save()
    response = act(client, page, action="paste", index="0")
    assert response.status_code == 400 and draft(page) == [H1, form]
    # Sense res copiat, tampoc.
    session = client.session
    del session["website.editor.clipboard"]
    session.save()
    assert "no es pot fer" in act(client, page, action="paste", index="0").content.decode()
    assert draft(page) == [H1, form]
    assert "no es pot fer" in act(client, page, action="copy", index="7").content.decode()


def test_criterion_7_each_reviewer_warning_leads_to_its_block(page, president):
    low = block("heading", text="Massa avall", level=3)
    link = block("button", label="Vés-hi", target="/no-hi-es/", style="primary")
    again = block("button", label="Un altre", target="/", style="primary")
    section = {"kind": "section", "columns": [[]]}
    blocks = [H1 | {"hidden": True}, low, link, section, again]
    pages.save_draft(page, blocks, president)
    found = dict(review.located(page, blocks))
    assert found["Hi ha un títol de nivell 3 abans de cap títol de nivell 2."] == 1
    assert found["L'enllaç «/no-hi-es/» no porta a cap pàgina publicada."] == 2
    assert found["Hi ha una secció buida."] == 3
    assert found["Hi ha més d'un botó principal a la pàgina; deixa'n només un."] == 4
    assert review.review(page, blocks) == list(found)  # els mateixos avisos i el mateix ordre
    html = admin_client(president).get(url(page)).content.decode()
    for index in (1, 2, 3, 4):
        assert f'<a href="?bloc={index}#titol-bloc" data-porta-a="{index}">' in html
    # Un avís de tota la pàgina no porta a cap bloc.
    page.share_title = "t" * (pages.SHARE_TITLE_MAX + 1)
    page.save()
    assert review.located(page, [H1])[-1][1] is None


# La revisió independent (27/12/2026): la pantalla d'abans, la resposta perduda i els símbols.


def outdated(page, president) -> int:
    """Una altra persona treu «Un»: la pantalla es queda amb la revisió que torna."""
    revision = pages.draft_state(page)[1]
    pages.save_draft(page, [H2, H3], president)
    return revision


def test_choosing_with_an_old_revision_shows_the_draft_as_it_is_and_chooses_nothing(
    page, president
):
    client = admin_client(president)
    old = outdated(page, president)
    seen = {**SCRIPT, "X-Editor-Revision": str(old)}
    response = client.get(url(page) + "?bloc=0", headers=seen)
    html = response.content.decode()
    assert response.status_code == 409 and "esborrany ha canviat mentrestant" in html
    assert "Torna a carregar" not in html  # ja té l'esborrany tal com és
    # Cap bloc triat: el número 0 ara és «Dos», i «Treu» l'esborraria.
    assert 'data-triat=""' in html and 'value="remove"' not in html and 'value="Dos"' not in html
    assert f'data-revision="{old + 1}"' in html
    assert re.findall(r'data-num="(\d)"(?: data-de="(\d)")?', preview(html)) == [
        ("0", ""), ("1", "")
    ]  # fmt: skip
    # Amb la revisió bona, com sempre.
    seen["X-Editor-Revision"] = str(old + 1)
    response = client.get(url(page) + "?bloc=0", headers=seen)
    assert response.status_code == 200 and "data-previa" not in response.content.decode()


@pytest.mark.parametrize("action", ["copy", "undo", "redo"])
def test_copy_undo_and_redo_with_an_old_revision_are_refused(page, president, action):
    client = admin_client(president)
    data = {"revision": str(outdated(page, president)), "action": action, "index": "0"}
    response = client.post(url(page, "editor_action"), data, headers=SCRIPT)
    html = response.content.decode()
    assert response.status_code == 409 and "esborrany ha canviat mentrestant" in html
    assert "data-de=" not in preview(html)  # la vista prèvia, sencera
    assert "website.editor.clipboard" not in client.session and draft(page) == [H2, H3]


def test_a_save_whose_answer_was_lost_is_accepted_again_but_never_over_another_person(
    page,
    president,
    make_admin,  # noqa: F811
):
    client = admin_client(president)
    start = pages.draft_state(page)[1]
    data = {"revision": str(start), "action": "update", "index": "0",
            "base": editor.fingerprint(H1), "level": "2"}  # fmt: skip
    data["screen"] = screen(client, page)
    first = client.post(url(page, "editor_action"), {**data, "text": "Un i"}, headers=SCRIPT)
    assert first.status_code == 200 and draft(page)[0]["text"] == "Un i"
    # La resposta no arriba: el navegador ho torna a enviar amb la `base` i la revisió d'abans.
    again = client.post(url(page, "editor_action"), {**data, "text": "Un i mig"}, headers=SCRIPT)
    assert again.status_code == 200 and draft(page)[0]["text"] == "Un i mig"
    assert "data-de=" in preview(again.content.decode())  # només hi havia el seu desat: al dia
    # També el desat automàtic, tantes vegades com calgui.
    auto = client.post(url(page, "autosave"), {**data, "text": "Un i tres quarts"})
    assert auto.status_code == 200 and auto.json()["revision"] == start + 3
    assert draft(page)[0]["text"] == "Un i tres quarts"
    # Una altra sessió amb la mateixa `base` no hi passa.
    other = admin_client(make_admin(R.PRESIDENT))
    assert other.post(url(page, "autosave"), {**data, "text": "D'un altre"}).status_code == 409
    # Si entremig algú altre ha desat un altre bloc, es desa, però la pantalla ja no va al dia.
    pages.save_draft(page, [draft(page)[0], H2], president)
    assert client.post(url(page, "autosave"), {**data, "text": "Un"}).json()["revision"] is None
    # I si ha canviat aquest bloc, el 409 de sempre: res trepitjat.
    theirs = block("heading", text="D'una altra persona")
    pages.save_draft(page, [theirs, H2], president)
    for name in ("editor_action", "autosave"):
        response = client.post(url(page, name), {**data, "text": "Meu"}, headers=SCRIPT)
        assert response.status_code == 409 and draft(page)[0] == theirs


def test_the_short_name_keeps_the_symbols_that_are_not_emojis():
    name = summary({"kind": "heading", "text": "Aigua a 14 °C ©️ 2026 🐟 ™"})
    assert name == "Títol · Aigua a 14 °C © 2026"


def test_the_save_button_has_a_name_for_the_focus_to_come_back(page, president):
    html = admin_client(president).get(url(page) + "?bloc=0").content.decode()
    assert 'id="editor-desa"' in html


# La segona revisió (27/12/2026): dues pestanyes, la pantalla que ja anava enrere i el bloc que ja
# no hi és.


def screen(client, page, index=0) -> str:
    """El valor ocult de cada pintada del panell: un reenviament només val des de la mateixa."""
    html = client.get(url(page) + f"?bloc={index}").content.decode()
    return re.search(r'name="screen" value="([\w-]+)"', html)[1]


def test_a_resend_only_passes_from_the_screen_that_saved(page, president):
    client = admin_client(president)
    pages.save_draft(page, [H1, H1, H3], president)
    # Dues pestanyes de la mateixa persona sobre el mateix bloc, i una tercera sobre un d'igual.
    one, two, twin = screen(client, page), screen(client, page), screen(client, page, 1)
    assert len({one, two, twin}) == 3
    data = {"revision": str(pages.draft_state(page)[1]), "action": "update", "index": "0",
            "base": editor.fingerprint(H1), "level": "2"}  # fmt: skip
    first = {**data, "screen": one, "text": "De la primera"}
    assert client.post(url(page, "editor_action"), first, headers=SCRIPT).status_code == 200
    # La segona, amb la mateixa `base`, no és cap reenviament: no trepitja la primera.
    for extra in ({"screen": two}, {}):
        for name in ("editor_action", "autosave"):
            late = {**data, **extra, "text": "De la segona"}
            assert client.post(url(page, name), late, headers=SCRIPT).status_code == 409
            assert draft(page)[0]["text"] == "De la primera"
    # Algú mou el bloc desat al lloc del que era igual: el formulari d'aquell tampoc no hi passa.
    pages.save_draft(page, [H1, draft(page)[0], H3], president)
    moved = {**data, "index": "1", "screen": twin, "text": "De l'altre bloc"}
    assert client.post(url(page, "autosave"), moved).status_code == 409
    assert draft(page)[1]["text"] == "De la primera"
    # La primera, si no li havia arribat la resposta, sí.
    pages.save_draft(page, [draft(page)[1], H1, H3], president)
    again = client.post(url(page, "autosave"), {**first, "text": "Primera, bis"})
    assert again.status_code == 200 and draft(page)[0]["text"] == "Primera, bis"


def test_a_resend_does_not_bring_up_to_date_a_screen_that_was_already_behind(page, president):
    client = admin_client(president)
    data = {"revision": str(pages.draft_state(page)[1]), "action": "update", "index": "0",
            "base": editor.fingerprint(H1), "level": "2"}  # fmt: skip
    data["screen"] = screen(client, page)
    # Una altra persona canvia un altre bloc abans del primer enviament.
    theirs = block("heading", text="D'una altra persona")
    pages.save_draft(page, [H1, theirs, H3], president)
    first = client.post(url(page, "autosave"), {**data, "text": "Un i"})
    assert first.status_code == 200 and first.json()["revision"] is None
    # La resposta es perd. El reenviament tampoc no posa la pantalla al dia: amb la revisió nova,
    # «Publica» publicaria el canvi de l'altra persona sense haver-lo vist.
    again = client.post(url(page, "autosave"), {**data, "text": "Un i mig"})
    assert again.status_code == 200 and again.json()["revision"] is None
    whole = client.post(url(page, "editor_action"), {**data, "text": "Un"}, headers=SCRIPT)
    assert whole.status_code == 200 and "data-de=" not in preview(whole.content.decode())
    assert [b["text"] for b in draft(page)] == ["Un", "D'una altra persona", "Tres"]


def test_what_cannot_be_done_is_not_answered_as_done(page, president):
    client = admin_client(president)
    data = {"revision": str(pages.draft_state(page)[1]), "action": "update", "index": "2",
            "base": editor.fingerprint(H3), "level": "2", "text": "Tres i"}  # fmt: skip
    pages.save_draft(page, [H1, H2], president)  # una altra persona treu «Tres»
    response = client.post(url(page, "editor_action"), data, headers=SCRIPT)
    html = response.content.decode()
    # 409: editor-web.js no envia el «Publica» que esperava i deixa el text a la pantalla.
    assert response.status_code == 409 and "Aquest bloc ja no hi és" in html
    assert draft(page) == [H1, H2] and "data-de=" not in preview(html)
    assert 'data-tros="panell"' in html and 'name="base"' not in html
    assert act(client, page, action="up", index="0").status_code == 409


# La tercera revisió (27/12/2026): un 400 no posa el formulari al dia, i com se surt d'un desat
# automàtic rebutjat.


@pytest.mark.parametrize("theirs", [[block("heading", text="D'una altra persona"), H2, H3],
                                    [H2, H1, H3]])  # fmt: skip
def test_a_form_refused_for_a_field_keeps_the_base_it_was_sent_with(page, president, theirs):
    client = admin_client(president)
    token = screen(client, page)
    data = {"revision": str(pages.draft_state(page)[1]), "action": "update", "index": "0",
            "base": editor.fingerprint(H1), "screen": token, "level": "2"}  # fmt: skip
    data["text"] = "Meu"
    pages.save_draft(page, theirs, president)  # una altra persona desa el bloc, o el mou
    wrong = {**data, "anchor": "Amb Majúscules"}
    refused = client.post(url(page, "editor_action"), wrong, headers=SCRIPT)
    html = refused.content.decode()
    assert refused.status_code == 400 and f'name="screen" value="{token}"' in html
    # Es corregeix el camp i es desa amb el que ha tornat el formulari: és un conflicte, no un
    # desat que trepitja el que hi ha ara.
    data["base"] = re.search(r'name="base" value="(\w*)"', html)[1]
    fixed = client.post(url(page, "editor_action"), data, headers=SCRIPT)
    assert fixed.status_code == 409 and draft(page) == theirs


def test_a_form_refused_for_a_field_brings_what_another_person_changed(page, president):
    client = admin_client(president)
    data = {"revision": str(pages.draft_state(page)[1]), "action": "update", "index": "0",
            "base": editor.fingerprint(H1), "screen": screen(client, page), "level": "2",
            "text": "Meu", "anchor": "Amb Majúscules"}  # fmt: skip
    refused = client.post(url(page, "editor_action"), data, headers=SCRIPT)
    assert refused.status_code == 400 and "data-previa" not in refused.content.decode()
    # Una altra persona canvia un altre bloc. El 400 porta la revisió nova: també la vista prèvia,
    # o «Publica» passaria amb un text que aquesta pantalla no ha ensenyat mai.
    pages.save_draft(page, [H1, H2, block("heading", text="D'una altra persona")], president)
    refused = client.post(url(page, "editor_action"), data, headers=SCRIPT)
    assert refused.status_code == 400
    assert "D&#x27;una altra persona" in preview(refused.content.decode())


def test_a_refused_autosave_says_how_to_go_on(page, president):
    client = admin_client(president)
    data = {"revision": str(pages.draft_state(page)[1]), "index": "2",
            "base": editor.fingerprint(H3), "level": "2", "text": "Meu"}  # fmt: skip
    pages.save_draft(page, [H1, H2, block("heading", text="D'una altra persona")], president)
    changed = client.post(url(page, "autosave"), data)
    assert changed.status_code == 409 and "no s'ha desat res" in changed.json()["error"]
    assert "«Desa el bloc» torna a carregar la versió actual" in changed.json()["error"]
    pages.save_draft(page, [H1, H2], president)
    gone = client.post(url(page, "autosave"), data)
    assert gone.status_code == 409 and "Aquest bloc ja no hi és" in gone.json()["error"]
    assert "clica «Desa el bloc» per continuar" in gone.json()["error"]


# Dues persones: «Desfés» i «Refés» mai no desfan la feina d'una altra (P-1302 = B, decisió 135).
EMPTIED = "historial de «Desfés» i «Refés»"  # l'avís


def buttons(html) -> list:
    """Si «Desfés» i «Refés» es poden prémer."""
    return [
        not re.search(rf'id="editor-{name}"[^>]* disabled', html) for name in ("desfes", "refes")
    ]


@pytest.mark.parametrize("action", ["undo", "redo"])
def test_undo_never_takes_away_what_another_person_saved(page, president, action):
    client = admin_client(president)
    act(client, page, action="up", index="1")
    act(client, page, action="up", index="2")
    act(client, page, action="undo")  # ara hi ha una cosa per desfer i una per refer
    theirs = [H3, *draft(page)]
    pages.save_draft(page, theirs, president)  # una altra persona, fora d'aquesta sessió
    # La petició arriba igualment, i amb la revisió bona: no es desfà res, i es diu una sola vegada.
    response = act(client, page, action=action)
    html = response.content.decode()
    assert draft(page) == theirs
    assert EMPTIED in html and page.title in html and buttons(html) == [False, False]
    again = act(client, page, action=action).content.decode()
    assert draft(page) == theirs and EMPTIED not in again


def test_the_history_is_emptied_with_the_notice_when_the_screen_catches_up(page, president):
    client = admin_client(president)
    act(client, page, action="up", index="1")
    old = pages.draft_state(page)[1]
    theirs = [H3, *draft(page)]
    pages.save_draft(page, theirs, president)
    # «Desfés» des de la pantalla d'abans: el conflicte de sempre, i ja amb els botons apagats.
    response = act(client, page, action="undo", revision=str(old))
    html = response.content.decode()
    assert response.status_code == 409 and EMPTIED in html and buttons(html) == [False, False]
    # A partir d'aquí l'historial torna a començar.
    assert buttons(act(client, page, action="up", index="1").content.decode()) == [True, False]
    pages.save_draft(page, theirs, president)
    html = client.get(url(page)).content.decode()  # en tornar a obrir la pàgina, també
    assert EMPTIED in html and buttons(html) == [False, False]


def test_a_slow_preview_does_not_bring_the_old_history_back(page, president, monkeypatch):
    """La vista prèvia es demana abans d'una acció i acaba després: no torna a desar la sessió
    d'abans, i una persona sola conserva el seu «Desfés», sense cap avís."""
    client, other = admin_client(president), Client()
    act(client, page, action="up", index="1")
    other.cookies = client.cookies.copy()
    render = editor_live.renderer.render_blocks

    def slow(*args, **kwargs):
        monkeypatch.setattr(editor_live.renderer, "render_blocks", render)
        act(other, page, action="up", index="2")
        return render(*args, **kwargs)

    monkeypatch.setattr(editor_live.renderer, "render_blocks", slow)
    assert (
        client.get(reverse("administration:website_page_preview", args=[page.pk])).status_code
        == 200
    )
    for _ in range(2):
        response = act(client, page, action="undo")
        assert response.status_code == 200 and EMPTIED not in response.content.decode()


@pytest.mark.parametrize("auto", [True, False])
def test_after_a_save_over_another_persons_only_that_save_is_undone(page, president, auto):
    """«Desa el bloc» i el desat automàtic passen si l'altra persona ha tocat un altre bloc."""
    client = admin_client(president)
    act(client, page, action="down", index="0")  # Dos, Un, Tres
    seen = pages.draft_state(page)[1]
    theirs = [*draft(page)[:2], block("heading", text="D'una altra persona")]
    pages.save_draft(page, theirs, president)
    data = {"index": "0", "text": "Meu", "level": "2", "revision": str(seen)}
    if auto:
        data["base"] = editor.fingerprint(H2)
        assert client.post(url(page, "autosave"), data).status_code == 200
    else:
        html = act(client, page, action="update", **data).content.decode()
        assert EMPTIED in html and buttons(html) == [True, False]
    assert draft(page)[0]["text"] == "Meu"
    act(client, page, action="undo")
    assert draft(page) == theirs  # el meu desat, desfet; el de l'altra persona, no
    act(client, page, action="undo")
    assert draft(page) == theirs
