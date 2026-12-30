"""ENC-162 (decisió 134, lot J; RN-M07-31): columnes d'1 a 3 amb blocs a dins, i moure un bloc a
qualsevol lloc de la pàgina. Al servidor; arrossegar, a DISSENY. Només dades inventades."""

import html as entities

import pytest
from django.core.exceptions import ValidationError

from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import blocks, editor, editor_forms, library, media, pages, render, review
from apps.website.models import PageVersion, Pattern, SharedBlock
from apps.website.tests.test_blocks_106 import block
from apps.website.tests.test_editor_sense_recarregar_enc158 import act, draft, preview, url
from apps.website.tests.test_fotos_pagina_enc161 import RIGHT_HALF, add

pytestmark = pytest.mark.django_db
A, B, C, D, E = (block("heading", text=t) for t in ("Aaa", "Bbb", "Ccc", "Ddd", "Eee"))
NESTED = "Una secció amb columnes no pot anar dins d'una columna."


def section(*columns):
    return {"kind": "section", "columns": [list(column) for column in columns]}


BLOCKS = [A, section([B, C], []), D]


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


@pytest.fixture
def client(admin):
    return admin_client(admin)


@pytest.fixture
def page(admin):
    page = pages.save_page(None, actor=admin, slug="amb-columnes", title="Inventada")[0]
    pages.save_draft(page, BLOCKS, admin)
    return page


def said(response) -> str:
    """Els missatges de la resposta: el que diu el lector de pantalla."""
    piece = response.content.decode().split('data-tros="missatges"')[1].split("</form>")[0]
    return entities.unescape(piece.split('data-tros="blocs"')[0])


@pytest.mark.parametrize(
    ("place", "to", "expected", "at"),
    [
        ("0", "1.1.-1", [section([B, C], [A]), D], "0.1.0"),  # cap a una columna buida
        ("2", "1.0.0", [A, section([B, D, C], [])], "1.0.1"),  # entre dos blocs d'una columna
        ("1.0.0", "1.1.-1", [A, section([C], [B]), D], "1.1.0"),  # d'una columna a una altra
        ("1.0.0", "1.0.1", [A, section([C, B], []), D], "1.0.1"),  # dins de la mateixa
        ("1.0.1", "1.0.-1", [A, section([C, B], []), D], "1.0.0"),
        ("1.0.1", "-1", [C, A, section([B], []), D], "0"),  # cap a fora
        ("1.0.0", "2", [A, section([C], []), D, B], "3"),
        ("0", "2", [section([B, C], []), D, A], "2"),  # a la llista de la pàgina
        ("2", "-1", [D, A, section([B, C], [])], "0"),
        ("1", "-1", [section([B, C], []), A, D], "0"),  # la secció sencera
    ],
)
def test_a_block_moves_anywhere_and_the_answer_says_where_it_is(
    client, page, place, to, expected, at
):
    response = act(client, page, action="move", index=place, to=to)
    assert response.status_code == 200 and draft(page) == expected
    assert f'data-triat="{at}"' in response.content.decode()
    assert editor.where(expected, editor.parse_place(at)) in said(response)
    # «Desfés» torna el bloc on era i «Refés», on s'havia mogut.
    act(client, page, action="undo")
    assert draft(page) == BLOCKS
    act(client, page, action="redo")
    assert draft(page) == expected


def test_criterion_3_the_place_is_said_in_words(client, page):
    told = said(act(client, page, action="move", index="0", to="1.0.0"))
    assert "«Títol · Aaa» és ara el bloc 2 de 3 de la columna 1 de 2, dins del bloc 1." in told
    told = said(act(client, page, action="move", index="0.0.1", to="1"))
    assert "«Títol · Aaa» és ara el bloc 3 de 3 de la pàgina." in told
    assert "bloc 1 de 2 de la columna 1" in said(act(client, page, action="up", index="0.0.1"))


def test_a_block_left_where_it_was_saves_nothing(client, page):
    revision = pages.draft_state(page)[1]
    for to in ("1.0.0", "1.0.-1"):
        response = act(client, page, action="move", index="1.0.0", to=to)
        assert response.status_code == 200 and "bloc 1 de 2 de la columna 1" in said(response)
    assert pages.draft_state(page)[1] == revision


def test_the_actions_of_the_page_also_work_inside_a_column(client, page):
    act(client, page, action="add", index="1.1.-1", kind="divider")
    assert draft(page)[1] == section([B, C], [{"kind": "divider"}])
    act(client, page, action="undo")
    act(client, page, action="down", index="1.0.0")
    assert draft(page)[1] == section([C, B], [])
    act(client, page, action="up", index="1.0.1")
    act(client, page, action="duplicate", index="1.0.0")
    assert draft(page)[1] == section([B, B, C], [])
    act(client, page, action="remove", index="1.0.1")
    act(client, page, action="hide", index="1.0.0")
    assert draft(page)[1] == section([{**B, "hidden": True}, C], [])
    act(client, page, action="hide", index="1.0.0")
    act(client, page, action="copy", index="2")
    act(client, page, action="paste", index="1.1.-1")
    assert draft(page)[1]["columns"][1] == [D]
    # El formulari d'un bloc de dins, i el desat automàtic amb el mateix lloc.
    opened = client.get(url(page) + "?bloc=1.0.1", headers={"X-Editor": "1"}).content.decode()
    assert 'data-triat="1.0.1"' in opened and 'value="Ccc"' in opened
    data = {"index": "1.0.1", "text": "Canviat", "level": "2", "base": editor.fingerprint(C),
            "revision": str(pages.draft_state(page)[1])}  # fmt: skip
    saved = client.post(url(page, "autosave"), data)
    assert saved.status_code == 200 and saved.json()["name"] == "Títol · Canviat"
    assert draft(page)[1]["columns"][0][1]["text"] == "Canviat"
    # Algú altre l'ha tret mentrestant: no se n'escriu cap altre.
    act(client, page, action="remove", index="1.0.1")
    assert client.post(url(page, "autosave"), data).status_code == 409


def test_a_photo_is_put_and_framed_inside_a_column(client, page, admin):
    ref = str(add(admin).key)
    act(client, page, action="add", index="1.1.-1", kind="image", ref=ref)
    act(client, page, action="frame", index="1.1.0", ref=ref, crop=RIGHT_HALF, focal="")
    act(client, page, action="add", index="1.1.0", kind="image")
    act(client, page, action="photo", index="1.1.1", field="media", position="", ref=ref)
    framed, image = draft(page)[1]["columns"][1]
    assert image == {"kind": "image", "media": ref}
    assert framed == {**image, "framing": {ref: {"crop": RIGHT_HALF}}}


def test_a_section_is_added_and_its_columns_go_from_1_to_3(client, page):
    act(client, page, action="add", index="2", kind="section")
    assert draft(page)[3] == section([], [])
    act(client, page, action="columns", index="1", columns="3")
    assert draft(page)[1] == section([B, C], [], [])
    act(client, page, action="move", index="0", to="1.2.-1")
    # En treure columnes no es perd cap bloc: passen a l'última que queda, en l'ordre de lectura.
    act(client, page, action="columns", index="0", columns="1")
    assert draft(page)[0] == section([B, C, A])
    before = draft(page)
    for index, columns in (("0", "4"), ("0", "0"), ("0", ""), ("1", "2")):
        response = act(client, page, action="columns", index=index, columns=columns)
        assert response.status_code == 409
    assert (
        act(client, page, action="add", index="0", kind="section", columns="4").status_code == 409
    )
    assert draft(page) == before


def test_the_editor_offers_every_kind_that_can_be_added(client, page):
    """Un tipus nou sense lloc al tauler (`GROUPS`), sinònims o icona no passa d'aquí."""
    Setting.objects.filter(key__startswith="website.", initial_value=False).update(
        initial_value=True
    )
    html = client.get(url(page)).content.decode()
    offered = {k for k in blocks.CATALOG if f'name="kind" value="{k}"' in html}
    assert offered == set(blocks.CATALOG) - {"shared"}
    assert offered <= set(editor_forms.SYNONYMS) and offered <= set(editor_forms.ICONS)


def test_criterion_2_a_section_never_goes_inside_a_column(client, page, admin):
    pages.save_draft(page, [*BLOCKS, section([E])], admin)
    inner = {"index": "1.1.-1"}
    act(client, page, action="copy", index="3")
    Pattern.objects.all().delete()
    library.save_pattern("Amb columnes", [section([A])], admin)
    shared = library.save_shared("Compartida", section([A]), admin).shared
    before = draft(page)
    tries = [
        act(client, page, action="add", kind="section", **inner),
        act(client, page, action="move", index="3", to="1.1.-1"),
        act(client, page, action="move", index="1", to="1.1.-1"),  # dins d'ella mateixa
        act(client, page, action="paste", **inner),
    ]
    for data in ({"action": "insert_pattern", "pattern": Pattern.objects.get().pk},
                 {"action": "insert_shared", "shared": shared.pk}):  # fmt: skip
        data |= {"revision": str(pages.draft_state(page)[1]), **inner}
        tries.append(client.post(url(page, "library"), data))
    for response in tries:
        assert response.status_code == 400
        assert NESTED in entities.unescape(response.content.decode())
    assert draft(page) == before
    # Un bloc compartit que ja era a la pàgina, en moure'l; i tot el que es desa o es publica.
    pages.save_draft(page, [*BLOCKS, {"kind": "shared", "shared": shared.pk}], admin)
    assert act(client, page, action="move", index="3", to="1.1.-1").status_code == 400
    for publishing in (False, True):
        for inside in (section([A]), {"kind": "shared", "shared": shared.pk}):
            with pytest.raises(ValidationError, match="Una secció amb columnes no pot anar"):
                pages.validate_blocks([section([inside])], publishing=publishing)


def test_a_pattern_or_a_shared_block_without_columns_goes_inside_a_column(client, page, admin):
    library.save_pattern("Dos títols", [D, E], admin)
    data = {"action": "insert_pattern", "pattern": Pattern.objects.get(name="Dos títols").pk}
    data |= {"index": "1.0.0", "revision": str(pages.draft_state(page)[1])}
    client.post(url(page, "library"), data)
    assert draft(page)[1] == section([B, D, E, C], [])
    response = client.post(url(page, "library"), {
        "action": "make_shared", "name": "Un títol", "index": "1.0.0",
        "revision": str(pages.draft_state(page)[1]),
    })  # fmt: skip
    assert response["Location"].endswith("?bloc=1.0.0")
    shared = SharedBlock.objects.get(name="Un títol")
    assert draft(page)[1]["columns"][0][0]["shared"] == shared.pk
    # El seu contingut s'edita des de dins de la columna.
    data = {"action": "update_shared", "index": "1.0.0", "text": "Per a tothom", "level": "2",
            "base": editor.fingerprint(B)}  # fmt: skip
    client.post(url(page, "library"), data)
    assert library.current_shared([shared.pk])[shared.pk]["text"] == "Per a tothom"


@pytest.mark.parametrize(
    "data",
    [
        {"action": "move", "index": "0"},  # sense destinació
        {"action": "move", "index": "0", "to": "1.2.-1"},  # aquella columna no hi és
        {"action": "move", "index": "0", "to": "1.0.2"},
        {"action": "move", "index": "0", "to": "2.0.-1"},  # no és cap secció
        {"action": "move", "index": "1.0.5", "to": "0"},
        {"action": "move", "index": "0", "to": "1.0"},
        {"action": "up", "index": "1.0.0"},
        {"action": "down", "index": "1.0.1"},
        {"action": "add", "index": "7", "kind": "divider"},
    ],
)
def test_a_place_that_does_not_exist_changes_nothing(client, page, data):
    assert act(client, page, **data).status_code == 409 and draft(page) == BLOCKS


def test_a_screen_behind_moves_nothing(client, page, admin):
    revision = str(pages.draft_state(page)[1])
    pages.save_draft(page, [E, *BLOCKS], admin)
    for to in ("1.0.0", "0"):  # també si el deixa on creu que ja era
        response = act(client, page, action="move", index="0", to=to, revision=revision)
        assert response.status_code == 409
    assert draft(page) == [E, *BLOCKS]


def test_the_places_to_move_a_block_without_dragging_it(client, page):
    def offered(place):
        response = client.get(url(page) + f"?bloc={place}")
        return dict(response.context["destinations"])

    found = offered("1.0.0")
    assert list(found) == [-1, 0, 1, "1.1.-1", "1.0.1", 2]
    assert found["1.1.-1"] == "Bloc 2, columna 2: A dalt"
    assert found["1.0.1"] == "Bloc 2, columna 1: Després de «Títol · Ccc»"
    assert list(offered("1")) == [-1, 2]  # una secció, només a la pàgina
    for place in found:  # tots funcionen
        assert act(client, page, action="move", index="1.0.0", to=str(place)).status_code == 200
        act(client, page, action="undo")
    context = client.get(url(page) + "?bloc=1.0.1").context
    assert (context["can_up"], context["can_down"]) == (True, False)
    assert [row["place"] for row in context["tree"]] == [0, 1, "1.0.0", "1.0.1", 2]


def test_the_preview_says_the_column_and_the_place_and_the_web_does_not(client, page, admin):
    hidden = {**B, "hidden": True}
    blocks = [section([hidden, C], []), A]
    pages.save_draft(page, blocks, admin)
    html = render.render_blocks(blocks, page, preview=True)
    assert '<div data-bloc="0">' in html and 'data-columna="1"' in html
    assert '<div data-dins="0.1">' in html and 'data-dins="0.0"' not in html  # l'amagat no surt
    public = render.render_blocks(blocks, page)
    assert "data-" not in public and public.index("Ccc") < public.index("Aaa")
    # D'una secció compartida, els blocs de dins no s'editen des de la pàgina.
    shared = library.save_shared("Compartida", section([C]), admin).shared
    html = render.render_blocks([{"kind": "shared", "shared": shared.pk}], page, preview=True)
    assert "Ccc" in html and "data-dins" not in html and "data-columna" not in html
    # Moure un bloc cap a una columna torna a pintar la secció, i res més.
    answer = act(client, page, action="move", index="1", to="0.1.-1").content.decode()
    assert "Aaa" in preview(answer) and preview(answer).count("data-num") == 1


def test_a_version_with_columns_opens_and_publishes_the_same(client, page, admin):
    old = [A, {**section([B], [C]), "background": "soft"}]
    PageVersion.objects.create(page=page, number=1, blocks=old, published_by=admin)
    other = pages.save_page(None, actor=admin, slug="antiga", title="Antiga")[0]
    PageVersion.objects.create(page=other, number=1, blocks=old, published_by=admin)
    assert editor.editing_blocks(other) == old
    assert client.get(url(other) + "?bloc=1").status_code == 200
    assert pages.publish_draft(other, admin).blocks == old


def test_the_checks_to_publish_reach_inside_the_columns(page, admin):
    Setting.objects.filter(key=render.IMAGES).update(initial_value=True)
    photo = add(admin)
    media.MediaAsset.objects.filter(pk=photo.pk).update(shows_people=True)  # sense consentiment
    blocks = [A, section([B], [C, {"kind": "image", "media": str(photo.key)}])]
    with pytest.raises(ValidationError):
        pages.publish_page(page, blocks, admin)
    assert str(photo.key) not in render.render_blocks(blocks, page)
    media.MediaAsset.objects.filter(pk=photo.pk).update(shows_people=False, alt_text="")
    with pytest.raises(ValidationError):
        pages.publish_page(page, blocks, admin)
    # L'avís porta al bloc de dins, i l'error diu quin és.
    told = dict(review.located(page, blocks))
    assert told["Alguna foto no té text alternatiu o ja no és a la biblioteca."] == "1.1.1"
    media.MediaAsset.objects.filter(pk=photo.pk).update(alt_text="Una barca")
    assert pages.publish_page(page, blocks, admin).number == 1
    assert "Foto: Autora Inventada" in render.render_blocks(blocks, page)  # el crèdit
    half = [A, section([B], [C, {"kind": "heading", "level": 2}])]
    told = dict(review.located(page, half))
    text = "El bloc 2 de la columna 2 del bloc 2 no és com el seu tipus demana"
    assert next(place for warning, place in told.items() if text in warning) == "1.1.1"


def test_walk_gives_the_place_of_each_block():
    found = [(editor.place_name(at), b.get("text")) for at, b in blocks.walk_places(BLOCKS)]
    assert found == [(0, "Aaa"), (1, None), ("1.0.0", "Bbb"), ("1.0.1", "Ccc"), (2, "Ddd")]
    assert all(editor.block_at(BLOCKS, at) is b for at, b in blocks.walk_places(BLOCKS))
