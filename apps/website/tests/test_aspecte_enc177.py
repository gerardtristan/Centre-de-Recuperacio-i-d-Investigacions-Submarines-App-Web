"""ENC-177 (decisió 134, lot J): l'aspecte de tota la pàgina (accent, lletres i cantonades) a
l'esborrany, a la versió i al públic, i la vista d'exemple de cada plantilla. Dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import page_templates, pages, schedule
from apps.website.models import Page, PageDraft, PageVersion, ScheduledAction
from apps.website.tests.test_blocks_106 import block
from apps.website.tests.test_editor_06a import draft, post
from apps.website.tests.test_page_scope_26b import (  # noqa: F401 (fixtures)
    admin,
    mine,
    other,
    scoped,
)

pytestmark = pytest.mark.django_db
R = Role.Code
H1, H2 = block("heading", text="Un"), block("heading", text="Dos")
START = {"accent": "accent", "font_pair": "club", "corners": "round"}
NEW = {"accent": "mari", "font_pair": "bitacola", "corners": "square"}
CLASSES = "pagina-accent-{accent} pagina-lletra-{font_pair} pagina-cantons-{corners}"


@pytest.fixture
def president(make_admin):  # noqa: F811
    return make_admin(R.PRESIDENT)


@pytest.fixture
def page(president):
    page = pages.save_page(None, actor=president, slug="aspecte-inventat", title="Aspecte")[0]
    pages.save_draft(page, [H1], president)
    return page


def url(name, *args):
    return reverse(f"administration:website_{name}", args=args)


def look(page):
    return pages.draft_look(Page.objects.get(pk=page.pk))


def public(page):
    return pages.page_look(Page.objects.get(pk=page.pk))


def pending(client, page):
    rows = client.get(url("pages")).context["rows"]
    return next(changed for row, changed, _waiting in rows if row.pk == page.pk)


def test_the_look_is_edited_in_the_draft_and_published_with_the_version(page, president):
    pages.publish_draft(page, president)
    client = admin_client(president)
    assert look(page) == public(page) == START and not pending(client, page)

    assert post(client, page, {"action": "look", **NEW}).status_code == 302
    assert look(page) == NEW and draft(page) == [H1]  # cap text no canvia
    assert public(page) == START and pending(client, page)
    assert CLASSES.format(**START) in Client().get("/aspecte-inventat/").content.decode()
    preview = client.get(url("page_preview", page.pk))
    assert CLASSES.format(**NEW) in preview.content.decode()

    version = pages.publish_draft(page, president)
    assert version.look == NEW == public(page) and not pending(client, page)
    assert CLASSES.format(**NEW) in Client().get("/aspecte-inventat/").content.decode()


def test_the_editor_and_the_preview_know_the_look_and_its_options(page, president):
    client = admin_client(president)
    for name in ("page_editor", "page_preview"):
        context = client.get(url(name, page.pk)).context
        assert context["look"] == START
        assert [
            (o["name"], [c["value"] for c in o["options"]]) for o in context["look_options"]
        ] == [
            ("accent", ["accent", "mari", "info"]),
            ("font_pair", ["club", "sobria", "bitacola"]),
            ("corners", ["round", "soft", "square"]),
        ]
    assert [str(o["label"]) for o in context["look_options"]] == [
        "Color d'accent", "Parella de lletres", "Cantonades",
    ]  # fmt: skip
    assert [str(c["label"]) for c in context["look_options"][1]["options"]] == [
        "Club", "Sòbria", "Bitàcola",
    ]  # fmt: skip


def test_a_missing_option_does_not_change_and_one_out_of_the_list_is_rejected(page, president):
    client = admin_client(president)
    post(client, page, {"action": "look", "corners": "soft"})
    assert look(page) == {**START, "corners": "soft"}
    revision = pages.draft_state(page)[1]
    # CA-M07-19: un color de fora de la llista no es desa, ni els altres valors que hi van.
    for bad in ({"accent": "vermell", "corners": "square"}, {"font_pair": ""}):
        assert post(client, page, {"action": "look", **bad}).status_code == 400
    assert look(page) == {**START, "corners": "soft"}
    assert pages.draft_state(page)[1] == revision
    with pytest.raises(ValidationError):
        pages.publish_page(page, [H1], president, look={"accent": "vermell"})
    assert not page.versions.exists()


def test_an_old_screen_is_told_and_changes_nothing(page, president):
    old = str(pages.draft_state(page)[1])
    pages.save_draft(page, [H2], president)
    response = post(admin_client(president), page, {"action": "look", **NEW, "revision": old})
    assert response.status_code == 409 and look(page) == START
    assert "L&#x27;esborrany ha canviat mentrestant" in response.content.decode()


def test_the_pieces_of_editor_web_js_bring_the_look_and_keep_the_block(page, president):
    response = post(admin_client(president), page, {"action": "look", "index": "0", **NEW},
                    headers={"X-Editor": "1"})  # fmt: skip
    assert response.status_code == 200
    assert response.context["look"] == NEW and response.context["selected"] == 0
    assert [origin for _i, origin, _html in response.context["preview"]] == [0]  # res per repintar


def test_undo_and_redo_carry_the_blocks_and_the_look(page, president):
    client = admin_client(president)
    post(client, page, {"action": "look", **NEW})
    post(client, page, {"action": "duplicate", "index": "0"})
    seen = []
    for action in ("undo", "undo", "redo", "redo"):
        post(client, page, {"action": action})
        seen.append((len(draft(page)), look(page)))
    assert seen == [(1, NEW), (1, START), (1, NEW), (2, NEW)]


def test_undo_has_no_limit_in_practice_and_each_block_is_kept_once(page, president):
    """«Desfer i refer sense límit dins de la sessió» (lot J): moltes passes, i cada bloc es desa a
    la sessió una sola vegada."""
    client, steps = admin_client(president), 70
    pages.save_draft(page, [H1, H2], president)
    for _step in range(steps):
        post(client, page, {"action": "down", "index": "0"})
    post(client, page, {"action": "remove", "index": "0"})
    history = client.session[f"website.editor2.{page.pk}"]
    assert len(history["undo"]) == steps + 1 and len(history["pool"]) == 2
    for _step in range(steps + 1):
        assert draft(page) != [] and post(client, page, {"action": "undo"}).status_code < 400
    assert draft(page) == [H1, H2]
    history = client.session[f"website.editor2.{page.pk}"]
    assert history["undo"] == [] and len(history["redo"]) == steps + 1
    for _step in range(steps + 1):
        post(client, page, {"action": "redo"})
    assert draft(page) == [H2]


def test_a_scheduled_publication_publishes_the_look(page, president):
    pages.save_draft(page, [H1], president, NEW)
    later = timezone.now() + datetime.timedelta(minutes=5)
    schedule.schedule(page, ScheduledAction.Action.PUBLISH, later, president)
    assert schedule.run_due(later + datetime.timedelta(minutes=1)) == 1
    assert public(page) == NEW == pages.current_version(page).look


def test_going_back_to_a_version_brings_its_look_and_an_old_one_keeps_todays(page, president):
    client = admin_client(president)
    # Una versió d'abans de l'ENC-177, com la deixa la migració: sense aspecte.
    PageVersion.objects.create(page=page, number=1, blocks=[H2], published_by=president)
    pages.save_draft(page, [H1], president, NEW)
    pages.publish_draft(page, president)
    pages.save_draft(page, [H1], president, START)
    pages.publish_draft(page, president)

    def back(number):
        client.post(url("page_revert", page.pk, number),
                    {"revision": pages.draft_state(page)[1]})  # fmt: skip
        return draft(page), look(page), public(page)

    assert back(2) == ([H1], NEW, NEW)
    assert back(1) == ([H2], NEW, NEW)
    # El que encara no s'ha publicat de l'aspecte tampoc no es publica de retruc ni es perd.
    pages.save_draft(page, [H1], president, START)
    assert back(1) == ([H2], START, NEW)


def test_saving_the_details_does_not_undo_a_look_published_meanwhile(page, president):
    stale = Page.objects.get(pk=page.pk)
    pages.publish_page(page, [H1], president, look=NEW)
    pages.save_page(stale, actor=president, share_title="Per compartir")
    assert public(page) == NEW
    with pytest.raises(ValueError, match="accent"):  # un sol lloc on canviar-lo
        pages.save_page(stale, actor=president, accent="info")


def test_a_draft_of_before_has_the_look_of_its_page(page, president):
    pages.publish_page(page, [H1], president, look=NEW)
    PageDraft.objects.filter(page=page).update(look={})
    assert look(page) == NEW and not pending(admin_client(president), page)
    pages.save_draft(page, [H2], president)
    assert PageDraft.objects.get(page=page).look == NEW


def test_the_look_asks_for_the_same_permission_as_the_blocks(scoped, mine, other):  # noqa: F811
    client = admin_client(scoped)  # WP1a «per pàgina»
    assert post(client, mine, {"action": "look", **NEW}).status_code == 302
    assert post(client, other, {"action": "look", **NEW}).status_code == 404
    assert (look(mine), look(other)) == (NEW, START)
    # Crear una pàgina demana l'abast «Sí»: la mostra d'una plantilla, també.
    assert client.get(url("template_preview", "portada")).status_code == 404


@pytest.mark.parametrize("template", Page.Template.values)
def test_each_template_has_a_real_preview_only_to_look_at(president, template):
    client = admin_client(president)
    before = (Page.objects.count(), PageDraft.objects.count())
    response = client.get(url("template_preview", template))
    html = response.content.decode()
    assert response["X-Frame-Options"] == "SAMEORIGIN" and "Content-Security-Policy" in response
    assert CLASSES.format(**START) in html and 'data-theme="light"' in html
    # El mateix que es veurà a l'editor quan la pàgina sigui creada, bloc per bloc.
    page = pages.save_page(None, actor=president, slug="de-la-plantilla", title="T",
                           template=template)[0]  # fmt: skip
    pages.save_draft(page, page_templates.example(template), president)
    created = client.get(url("page_preview", page.pk)).content.decode()

    def body(text):
        return text.split("</h1>")[1]

    assert 'data-bloc="0"' in html and body(html) == body(created)
    assert (Page.objects.count(), PageDraft.objects.count()) == (before[0] + 1, before[1] + 1)
    assert 'data-theme="dark"' in client.get(
        url("template_preview", template) + "?tema=fosc").content.decode()  # fmt: skip


def test_the_template_preview_asks_for_what_creating_a_page_asks(page, president, make_admin):  # noqa: F811
    address = url("template_preview", "portada")
    client = admin_client(president)
    assert client.post(address).status_code == 405
    assert client.get(url("template_preview", "inventada")).status_code == 404
    assert client.get(reverse("administration:accounts"))["X-Frame-Options"] == "DENY"  # mai
    assert admin_client(make_admin(R.SECRETARY)).get(address).status_code == 404
    assert Client().get(address).status_code == 302
