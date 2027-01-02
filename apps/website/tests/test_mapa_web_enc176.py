"""ENC-176 (a) (decisió 134, lot J; RN-M07-30): el mapa de la web. Quina pàgina porta a quina, els
enllaços trencats, on no arriba ningú, i l'avís en retirar una pàgina enllaçada. Només dades
inventades."""

import sys
import time

import pytest
from django.conf import settings
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core.models import Role, RolePermission, Setting
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import blocks, library, link_map, menus, pages, review
from apps.website.models import FaqEntry, FaqTopic, Menu, MenuItem, Page, PageEditor
from apps.website.tests.test_blocks_106 import block

pytestmark = pytest.mark.django_db
R = Role.Code
MAP = reverse("administration:website_map")


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture(autouse=True)
def only_these():
    """El menú inicial i les pàgines inicials no hi compten."""
    MenuItem.objects.filter(parent__isnull=False).delete()
    MenuItem.objects.all().delete()


def new(admin, slug, *content, publish=True):
    page = pages.save_page(None, actor=admin, slug=slug, title=slug.title())[0]
    pages.save_draft(page, list(content), admin)
    if publish:
        pages.publish_draft(page, admin)
    page.refresh_from_db()
    return page


def to(url, label="Vés-hi"):
    return block("button", label=label, target=url)


def text(body):
    return {"kind": "text", "body": body}


def found(actor, page) -> dict:
    """{adreça: (estat, a la web, a l'esborrany)} dels enllaços d'una pàgina."""
    card = link_map.build(actor)[f"pagina-{page.pk}"]
    return {link.url: (link.status, link.live, link.draft) for link in card.links}


def menu_item(code, label, **fields):
    menu = Menu.objects.get_or_create(code=code, defaults={"name": code})[0]
    return MenuItem.objects.create(menu=menu, label=label, **fields)


def test_criterion_1_every_kind_of_internal_link_is_there(admin):
    target = new(admin, "desti")
    shared = library.save_shared("Crida", to("/desti/", "Des del compartit"), admin).shared
    card = {"title": "Projecte", "body": "[enllaç de targeta](/desti/)", "target": "/desti/"}
    source = new(
        admin, "origen",
        to("/desti/", "Botó"),
        text("Mira el [text](/desti/#part) i la [web](https://exemple.cat)."),
        {"kind": "section", "columns": [[to("/desti/", "Columna")]]},
        {"kind": "shared", "shared": shared.pk},
        {**to("/desti/", "Amagat"), "hidden": True},
        {"kind": "join_cta", "title": "Uneix-t'hi", "body": "Text"},
        {"kind": "project_cards", "items": [card]},
        publish=False,
    )  # fmt: skip
    menu_item(menus.MAIN, "Al menú", page=target)
    menu_item(menus.FOOTER, "Al peu", page=target)
    topic = FaqTopic.objects.create(name="Tema inventat")
    FaqEntry.objects.create(topic=topic, question="?", answer="[Ajuda](/desti/)", published=True)
    built = link_map.build(admin)
    inbound = {link.label: link for link in built[f"pagina-{target.pk}"].inbound}
    assert set(inbound) == {"Al menú", "Al peu", "Ajuda", "Botó", "text", "Columna",
                            "Des del compartit", "Projecte", "enllaç de targeta"}  # fmt: skip
    # Un botó diu quin camp en porta la destinació; un text o un bloc compartit, no.
    assert (inbound["Columna"].place, inbound["Columna"].field) == ("2.0.0", "target")
    assert (inbound["Projecte"].place, inbound["Projecte"].field) == ("6", "items_0_target")
    assert inbound["Des del compartit"].shared and not inbound["Des del compartit"].field
    assert not inbound["text"].field
    card = built[f"pagina-{source.pk}"]
    assert card.external == 1  # criteri 2: es compta
    assert found(admin, source)[reverse("members:join")] == ("ok", False, True)


def test_criterion_2_an_outside_link_is_never_visited(admin, monkeypatch):
    def no_network(*_args, **_kwargs):
        raise AssertionError("Una petició cap a fora")

    page = new(admin, "origen", to("https://exemple.cat/no-existeix/"), text("[c](mailto:a@b.cat)"))
    monkeypatch.setattr("urllib.request.OpenerDirector.open", no_network)
    monkeypatch.setattr("socket.create_connection", no_network)
    card = link_map.build(admin)[f"pagina-{page.pk}"]
    assert card.external == 2 and card.links == []


def test_what_does_not_arrive_and_why(admin):
    retired = new(admin, "retirada")
    pages.retire_page(retired, admin)
    new(admin, "pendent", publish=False)
    moved = new(admin, "abans")
    pages.save_page(moved, actor=admin, slug="ara")
    Setting.objects.filter(key="website.contact_enabled").update(initial_value=False)
    own = f"{settings.PUBLIC_SITE_URL}/ara/"
    page = new(admin, "origen", *map(to, (
        "/no-hi-es/", "/retirada/", "/pendent/", "/abans/", "/contacte/", "/activitats/",
        "/activitats/no-hi-es/mai/", own if own.startswith("https:") else "/ara/",
    )))  # fmt: skip
    states = {url: state for url, (state, _live, _draft) in found(admin, page).items()}
    assert states == {
        "/no-hi-es/": "missing", "/retirada/": "retired", "/pendent/": "unpublished",
        "/abans/": "ok", "/contacte/": "off", "/activitats/": "ok",
        "/activitats/no-hi-es/mai/": "missing", "/ara/": "ok",
    }  # fmt: skip


def test_the_web_and_the_draft_are_read_and_told_apart(admin):
    new(admin, "un"), new(admin, "dos"), new(admin, "tres")
    page = new(admin, "origen", to("/un/"), to("/dos/"))
    pages.save_draft(page, [to("/un/"), to("/tres/")], admin)
    assert found(admin, page) == {
        "/un/": ("ok", True, True), "/dos/": ("ok", True, False), "/tres/": ("ok", False, True),
    }  # fmt: skip
    built = link_map.build(admin)
    alone = {card.title for card in built.values() if card.alone}
    # A «Tres», un visitant encara no hi arriba: l'enllaç només és a l'esborrany.
    assert {"Tres", "Origen"} <= alone and not {"Un", "Dos"} & alone
    pages.publish_draft(page, admin)
    assert found(admin, page) == {"/un/": ("ok", True, True), "/tres/": ("ok", True, True)}


def test_a_page_that_only_leads_to_itself_is_alone_and_the_home_is_not(admin):
    mine = new(admin, "sola", to("/sola/"))
    home = new(admin, "casa")
    Page.objects.filter(pk=home.pk).update(template=Page.Template.HOME, menu_order=0)
    Page.objects.exclude(pk=home.pk).update(menu_order=9)
    Setting.objects.filter(key="website.public_home_enabled").update(initial_value=True)
    built = link_map.build(admin)
    assert built[f"pagina-{mine.pk}"].alone and not built[f"pagina-{home.pk}"].alone
    # El menú només compta si l'enllaç es veu.
    menu_item(menus.MAIN, "Sola", page=mine)
    assert not link_map.build(admin)[f"pagina-{mine.pk}"].alone


def test_a_shared_block_counts_as_it_was_published(admin):
    new(admin, "un"), new(admin, "dos")
    shared = library.save_shared("Crida", to("/un/"), admin).shared
    page = new(admin, "origen", {"kind": "shared", "shared": shared.pk})
    library.save_shared(shared, to("/dos/"), admin)
    assert found(admin, page) == {"/un/": ("ok", True, False), "/dos/": ("ok", False, True)}


def test_criterion_3_the_table_has_the_same_information(admin):
    new(admin, "desti")
    page = new(admin, "origen", to("/desti/", "Cap al destí"), to("/no-hi-es/", "Trencat"))
    html = admin_client(admin).get(MAP).content.decode()
    row = html.split("Cap al destí")[0].rsplit("<tr", 1)[1]
    assert f'data-de="pagina-{page.pk}"' in row and f"?bloc={0}" in row
    assert "Enllaç trencat" in html and "1 enllaç no porta a cap pàgina" in html
    assert "Ningú no hi arriba" in html
    listing = admin_client(admin).get(reverse("administration:website_pages")).content.decode()
    assert MAP in listing


def test_criterion_4_retiring_a_linked_page_says_from_where(admin):
    target = new(admin, "desti")
    new(admin, "origen", to("/desti/", "Cap al destí"))
    new(admin, "esborrany", to("/desti/", "Encara no"), publish=False)
    menu_item(menus.MAIN, "Al menú", page=target)
    client = admin_client(admin)
    before = client.get(reverse("administration:website_page_versions", args=[target.pk]))
    assert before.context["leading"] == ["Menú: «Al menú»", "Origen: «Cap al destí»"]
    assert "Menú: «Al menú»" in before.content.decode()
    after = client.post(
        reverse("administration:website_page_retire", args=[target.pk]), follow=True
    ).content.decode()  # fmt: skip
    # El menú deixa d'ensenyar-la tot sol; el botó, no.
    assert "Origen: «Cap al destí»" in after and "Encara no" not in after
    lonely = new(admin, "sense-enllacos")
    versions = client.get(reverse("administration:website_page_versions", args=[lonely.pk]))
    assert versions.context["leading"] == []


def test_criterion_5_a_hundred_pages_in_less_than_a_second_with_the_same_queries(admin):
    shared = library.save_shared("Crida", to("/p-1/"), admin).shared

    def grow(start, stop):
        for n in range(start, stop):
            links = " ".join(f"[e{k}](/p-{(n + k) % 100}/)" for k in range(5))
            new(admin, f"p-{n}", *[text(links)] * 5, to(f"/p-{(n + 1) % 100}/"),
                {"kind": "shared", "shared": shared.pk})  # fmt: skip

    def queries():
        with CaptureQueriesContext(
            connection,
        ) as captured:
            link_map.build(admin)
        return len(captured)

    grow(0, 3)
    few = queries()
    grow(3, 100)
    assert queries() == few
    # El segon és del mapa, no de la mesura de la cobertura del CI, que l'allarga: aquí s'atura.
    tracer = sys.gettrace()
    sys.settrace(None)
    try:
        started = time.perf_counter()
        built = link_map.build(admin)
        seconds = time.perf_counter() - started
    finally:
        sys.settrace(tracer)
    assert seconds < 1
    assert sum(len(card.links) for card in built.values()) >= 2700


def test_who_edits_only_one_page_sees_what_is_public_and_hers(make_admin, admin):  # noqa: F811
    RolePermission.objects.filter(
        role__code=R.COMMUNICATIONS_MANAGER, permission_code="website.pages"
    ).update(scope=SCOPE_OWN_PAGES)
    writer = make_admin(R.COMMUNICATIONS_MANAGER)
    other = new(admin, "publica", to("/publica-dos/", "A la web"))
    pages.save_draft(other, [to("/secreta/", "Esborrany aliè")], admin)
    new(admin, "publica-dos")
    new(admin, "secreta", publish=False)
    mine = new(admin, "meva", to("/secreta/", "Meu"), publish=False)
    PageEditor.objects.create(page=mine, account=writer)
    html = admin_client(writer).get(MAP).content.decode()
    assert "A la web" in html and "Meu" in html
    assert "Esborrany aliè" not in html and "Secreta" not in html
    assert found(writer, mine) == {"/secreta/": ("missing", False, True)}  # ni que existeix


@pytest.mark.parametrize("role", [R.SECRETARY, R.TREASURER, R.BOARD])
def test_without_wp1a_the_map_is_not_found(make_admin, role):  # noqa: F811
    assert admin_client(make_admin(role)).get(MAP).status_code == 404


def test_the_links_of_a_text_are_the_ones_the_web_paints():
    body = "[bo](/a/) [script](javascript:alert(1)) \\[no](/b/) **[fort *i*](/c/)**\n\n- [ll](/d/)"
    assert blocks.markdown_links(body) == [("/a/", "bo"), ("/c/", "fort i"), ("/d/", "ll")]
    assert blocks.markdown_links("") == blocks.markdown_links(None) == []


def test_the_reviewer_also_reads_the_links_inside_a_card(admin):
    card = {"title": "Projecte", "body": "[trencat](/no-hi-es/) i [bo](/#qui-som)"}
    page = new(admin, "origen", {"kind": "project_cards", "items": [card]}, publish=False)
    told = [w for w in review.review(page, pages.draft_state(page)[0]) if "no porta a cap" in w]
    assert told == ["L'enllaç «/no-hi-es/» no porta a cap pàgina publicada."]
