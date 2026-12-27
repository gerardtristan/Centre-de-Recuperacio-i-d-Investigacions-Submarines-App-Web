"""ENC-159 (decisió 134, lot J): escriure sobre la pàgina, al servidor. Obrir i desar sense tocar
res no canvia cap caràcter (criteri 1), la mateixa neteja decideix què és un enllaç (criteri 3), la
web pública no carrega ProseMirror (criteri 5) i el que s'edita a la vista prèvia diu quin camp és.
El que passa dins del navegador (2, 4 i 6), a `e2e/test_escriure_sobre_la_pagina.py`."""

import json
from html.parser import HTMLParser

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import editor, initial_pages, pages
from apps.website.blocks import render_markdown
from apps.website.models import MediaAsset, Page
from apps.website.tests.test_blocks_106 import VALID, block

pytestmark = pytest.mark.django_db
R = Role.Code
SCRIPT = {"X-Editor": "1"}


@pytest.fixture
def president(make_admin):  # noqa: F811
    return make_admin(R.PRESIDENT)


class Sent(HTMLParser):
    """El que envia un navegador en desar el formulari del bloc sense tocar-lo: els salts de línia
    com a CRLF, la primera opció d'una llista si no n'hi ha cap de triada, i només el que és
    marcat."""

    def __init__(self, html):
        super().__init__()
        self.data, self.inside, self.area, self.options = {}, False, None, None
        self.feed(html)

    def add(self, name, value):
        self.data.setdefault(name, []).append(value.replace("\r\n", "\n").replace("\n", "\r\n"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.inside = "data-desat-auto" in attrs
        elif not self.inside:
            return
        elif tag == "input" and attrs.get("name"):
            if attrs.get("type") not in ("radio", "checkbox") or "checked" in attrs:
                self.add(attrs["name"], attrs.get("value", ""))
        elif tag == "textarea":
            self.area = [attrs["name"], ""]
        elif tag == "select":
            self.options = [attrs["name"], None, None]
        elif tag == "option":
            self.options[1] = attrs["value"] if self.options[1] is None else self.options[1]
            if "selected" in attrs:
                self.options[2] = attrs["value"]

    def handle_data(self, data):
        if self.area:
            self.area[1] += data

    def handle_endtag(self, tag):
        if tag == "form":
            self.inside = False
        elif tag == "textarea" and self.area:
            # El primer salt de línia de dins d'un `textarea` no hi compta (HTML).
            self.add(self.area[0], self.area[1].removeprefix("\r").removeprefix("\n"))
            self.area = None
        elif tag == "select" and self.options:
            name, first, chosen = self.options
            self.add(name, first if chosen is None else chosen)
            self.options = None


def url(page, name="editor"):
    return reverse(f"administration:website_page_{name}", args=[page.pk])


def save_untouched(client, page, index):
    """Obre el bloc a l'editor i el desa tal com és."""
    html = client.get(url(page), {"bloc": index}, headers=SCRIPT).content.decode()
    response = client.post(url(page, "autosave"), Sent(html).data)
    assert response.status_code == 200, (page.slug, index, response.content.decode())


def photo(actor, name, publishable=True):
    return MediaAsset.objects.create(
        storage_key=name, content_type="image/jpeg", size_bytes=1, alt_text=name, uploaded_by=actor,
        author="Autora inventada" if publishable else "", licence_note="Permís", shows_people=False,
    )  # fmt: skip


def test_criterion_1_saving_the_initial_pages_untouched_changes_nothing(president):
    text = initial_pages.DATA.read_text(encoding="utf-8")
    names = {part.split('"')[0] for part in text.split('"@')[1:]}
    initial_pages.load(president, {name: str(photo(president, name).key) for name in names})
    client = admin_client(president)
    saved = 0
    for page in Page.objects.filter(slug__in=[p["slug"] for p in json.loads(text)["pages"]]):
        before = editor.editing_blocks(page)
        for index, one in enumerate(before):
            if one["kind"] == "shared":
                continue
            save_untouched(client, page, index)
            saved += 1
        assert editor.editing_blocks(page) == before
    assert saved > 50


@pytest.mark.parametrize("kind", [k for k in VALID if k != "shared"])
def test_criterion_1_no_block_changes_because_of_what_the_form_shows(president, kind):
    """Un bloc sense les variants triades, amb espais i CRLF dins del text i fotos que ara no es
    poden publicar (o en un altre ordre que el del selector)."""
    keys = [str(photo(president, f"f{n}", n < 3).key) for n in range(4)]
    one = {k: v for k, v in block(kind).items() if k not in ("background", "width", "columns",
           "size", "layout", "style", "tone", "image_side") or kind == "section"}  # fmt: skip
    if kind in ("gallery", "carousel"):
        one["media"] = [keys[2], keys[3], keys[0]]
    elif "media" in one:
        one["media"] = keys[3]
    for name in ("body", "answer"):
        if name in one:
            one[name] = "Un  text\r\namb *espais* \n\n- i una llista\n\n"
    page = pages.save_page(None, actor=president, slug="intacta", title="Inventada")[0]
    pages.save_draft(page, [one], president)
    save_untouched(admin_client(president), page, 0)
    assert editor.editing_blocks(page) == [one]


def test_the_variant_that_is_seen_is_the_one_the_form_shows_and_can_be_changed(president):
    """La crida «Fes-te soci» sense fons triat es pinta marina: el formulari ho ha de dir."""
    page = pages.save_page(None, actor=president, slug="crida", title="Inventada")[0]
    one = {"kind": "join_cta", "title": "Uneix-t'hi", "body": "Text."}
    pages.save_draft(page, [one], president)
    client = admin_client(president)
    data = Sent(client.get(url(page), {"bloc": 0}, headers=SCRIPT).content.decode()).data
    assert data["background"] == ["marine"]
    client.post(url(page, "autosave"), {**data, "background": "none"})
    assert editor.editing_blocks(page) == [{**one, "background": "none"}]


def one_block(president, block):
    """Una pàgina amb aquest bloc: `(opened, send)`, el que envia el formulari i com desar-lo."""
    page = pages.save_page(None, actor=president, slug="un-bloc", title="Inventada")[0]
    pages.save_draft(page, [block], president)
    client = admin_client(president)

    def opened():
        html = client.get(url(page), {"bloc": 0}, headers=SCRIPT).content.decode()
        return html, Sent(html).data

    def send(**changes):
        data = {k: v for k, v in {**opened()[1], **changes}.items() if v is not None}
        assert client.post(url(page, "autosave"), data).status_code == 200
        return editor.editing_blocks(page)[0]

    return opened, send


@pytest.mark.parametrize("kind", ["image", "file"])
def test_what_cannot_be_published_now_is_seen_and_only_removed_on_purpose(president, kind):
    asset = photo(president, "Calendari vell", False)
    if kind == "file":
        MediaAsset.objects.filter(pk=asset.pk).update(content_type="application/pdf")
    field, extra = {"image": ("media", "caption"), "file": ("file", "label")}[kind]
    opened, send = one_block(president, {"kind": kind, field: str(asset.key), extra: "Text"})
    html, data = opened()
    assert "Calendari vell (ara no es pot publicar)" in html and data[field] == [str(asset.key)]
    assert send(**{extra: "Un altre"}) == {"kind": kind, field: str(asset.key), extra: "Un altre"}
    assert field not in send(**{field: ""})  # «Cap foto» o «—»
    assert "Calendari vell" not in opened()[0]  # el selector ja no l'ofereix


def test_a_gallery_keeps_its_photos_and_their_order_and_the_new_ones_go_last(president):
    keys = [str(photo(president, f"f{n}", n != 1).key) for n in range(5)]
    shown = [keys[3], keys[1], keys[0]]  # la segona ara no es pot publicar
    opened, send = one_block(president, {"kind": "gallery", "media": shown})
    assert set(opened()[1]["media"]) == set(shown)
    assert send(media=[*opened()[1]["media"], keys[4]])["media"] == [*shown, keys[4]]
    assert send(media=[keys[0], keys[4], keys[3]])["media"] == [keys[3], keys[0], keys[4]]


def test_criterion_3_a_javascript_link_is_never_a_link_and_a_button_refuses_it(president):
    bad = "[Clica](javascript:alert(1)) i [això](JaVaScRiPt:alert(1)) i [bé](/qui-som/)"
    page = pages.save_page(None, actor=president, slug="enllacos", title="Inventada")[0]
    pages.save_draft(page, [block("text"), block("button")], president)
    client = admin_client(president)

    def send(index, **changes):
        html = client.get(url(page), {"bloc": index}, headers=SCRIPT).content.decode()
        return client.post(url(page, "autosave"), {**Sent(html).data, **changes})

    assert send(0, body=bad).status_code == 200  # RN-M07-10: es desa com a text
    preview = client.get(url(page, "preview")).content.decode()
    assert '<a href="/qui-som/">bé</a>' in preview and 'href="javascript' not in preview.lower()
    pages.publish_page(page, editor.editing_blocks(page), president)
    public = client.get("/enllacos/").content.decode()
    assert "[Clica](javascript:alert(1))" in public and 'href="javascript' not in public.lower()
    before = editor.editing_blocks(page)[1]
    assert send(1, target="javascript:alert(1)").status_code == 400
    assert editor.editing_blocks(page)[1] == before


def test_criterion_5_only_the_preview_of_the_editor_loads_prosemirror(president):
    page = pages.save_page(None, actor=president, slug="publica", title="Inventada")[0]
    pages.publish_page(page, [block("text"), block("heading"), block("button")], president)
    client = admin_client(president)
    preview = client.get(url(page, "preview"))
    assert "vendor/prosemirror/prosemirror.js" in preview.content.decode()
    # La vista prèvia compleix la política de la web pública: tot del mateix origen, cap estil ni
    # guió en línia.
    public = client.get("/publica/")
    policy = public["Content-Security-Policy"]
    assert preview["Content-Security-Policy"] == policy and "unsafe" not in policy
    for path in ("/publica/", "/noticies/", "/ajuda/"):
        html = client.get(path).content.decode().lower()
        for word in ("prosemirror", "escriu-", "data-camp", "data-md", "contenteditable"):
            assert word not in html, (path, word)


def test_the_preview_says_which_field_each_text_is(president):
    page = pages.save_page(None, actor=president, slug="camps", title="Inventada")[0]
    cards = block("project_cards")
    pages.save_draft(page, [block("text", title="T"), block("button"), cards], president)
    html = admin_client(president).get(url(page, "preview")).content.decode()
    names = [part.split('"')[0] for part in html.split('data-camp="')[1:]]
    expected = [f"items_{i}_{n}" for i in range(len(cards["items"])) for n in ("title", "body")]
    assert names == ["title", "body", "label", *expected]


@pytest.mark.parametrize(
    "text",
    [
        "Un\nparàgraf\n\n## Títol\nEnganxat\n- a\n- b\n\n\n1. x\n\n   y\n",
        '\n\n  Amb "cometes", <b> & accents: l·l, «è»',
        "CR sol\rwindows\r\n\r\ni un separador\u2028de línia",
        "",
    ],
)
def test_each_piece_of_the_preview_carries_its_markdown(text):
    """Els trossos, un darrere l'altre, són el text sencer; la resta de l'HTML no canvia."""
    pieces = []

    class Pieces(HTMLParser):
        def handle_starttag(self, tag, attrs):
            pieces.extend(value for name, value in attrs if name == "data-md")

    marked = render_markdown(text, source=True)
    Pieces().feed(marked)
    assert "".join(pieces) == text.replace("\r\n", "\n").replace("\r", "\n")
    assert len(pieces) == marked.count("data-md")
    if not pieces:
        assert marked == render_markdown(text)
