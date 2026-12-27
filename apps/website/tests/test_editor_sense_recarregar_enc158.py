"""ENC-158 (decisió 134, lot J): triar i moure un bloc sense recarregar. A una petició
d'`editor-web.js` (capçalera «X-Editor»), el servidor torna només els trossos de l'editor i els
blocs de la vista prèvia que han canviat. Criteris 1 a 3. Només dades inventades."""

import re

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import editor, pages
from apps.website.models import PageDraft
from apps.website.tests.test_blocks_106 import block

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
        assert response.status_code == 409 and "Una altra persona ha canviat" in html
        assert draft(page) == saved  # no trepitja res
        # La pantalla queda al dia sense recarregar: la revisió, la llista i tots els blocs.
        assert f'data-revision="{current}"' in html and "data-de=" not in preview(html)
        assert preview(html).count("data-num=") == len(saved) == html.count("<li data-index=")
    # El formulari que tenia obert sobre un bloc que l'altre ha mogut tampoc no es desa.
    typed = {"action": "update", "index": "0", "base": editor.fingerprint(H1), "text": "Meu",
             "level": "2", "revision": seen}  # fmt: skip
    response = second.post(url(page, "editor_action"), typed, headers=SCRIPT)
    assert "Una altra persona ha canviat" in response.content.decode() and draft(page) == saved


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
