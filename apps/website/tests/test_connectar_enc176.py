"""ENC-176 (b) (decisió 134, lot J; RN-M07-30): connectar des del mapa de la web. Afegir una
pàgina al menú, canviar on porta un botó i recordar on ha posat cadascú les targetes. Només dades
inventades."""

import pytest
from django.urls import reverse

from apps.core.models import AuditEntry, Role, RolePermission
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import library, link_map, menus, pages
from apps.website.models import MapLayout, MenuItem, PageDraft, PageEditor
from apps.website.tests.test_blocks_106 import block
from apps.website.tests.test_mapa_web_enc176 import MAP, new, only_these, to  # noqa: F401

pytestmark = pytest.mark.django_db
R = Role.Code
MENU = reverse("administration:website_map_menu")
PLACE = reverse("administration:website_map_place")


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def writer(make_admin):  # noqa: F811
    """Només edita les pàgines que té assignades: cap WP9."""
    role = RolePermission.objects.filter(role__code=R.COMMUNICATIONS_MANAGER)
    role.filter(permission_code="website.pages").update(scope=SCOPE_OWN_PAGES)
    role.filter(permission_code=menus.PERMISSION).delete()
    return make_admin(R.COMMUNICATIONS_MANAGER)


def connect(client, page, target, place="0", field="target", **data):
    data = {"place": place, "field": field, "to": target,
            "revision": str(pages.draft_state(page)[1]), **data}  # fmt: skip
    url = reverse("administration:website_map_button", args=[page.pk])
    return client.post(url, data, follow=True)


def blocks_of(page):
    return PageDraft.objects.get(page=page).blocks


def test_a_page_goes_to_the_end_of_the_menu_with_its_title(admin):
    first, second = new(admin, "un"), new(admin, "dos", publish=False)
    client = admin_client(admin)
    for page in (first, second):
        assert client.post(MENU, {"page": page.pk}).status_code == 302
    items = MenuItem.objects.filter(menu__code=menus.MAIN)
    assert [(i.label, i.page, i.parent) for i in items] == [
        ("Un", first, None),
        ("Dos", second, None),
    ]
    assert AuditEntry.objects.filter(action=menus.ACTION_ITEM_SAVED).exists()
    assert [i.label for i in menus.public_menu()["links"]] == ["Un"]  # la pendent, quan es publiqui
    # Dues vegades, no; ni una de retirada.
    assert client.post(MENU, {"page": first.pk}).status_code == 400
    retired = pages.retire_page(new(admin, "tres"), admin)
    assert client.post(MENU, {"page": retired.pk}).status_code == 400
    assert client.post(MENU, {"page": "x"}).status_code == 400
    assert items.count() == 2


def test_the_menu_needs_wp9(admin, writer):
    page = new(admin, "meva")
    PageEditor.objects.create(page=page, account=writer)
    client = admin_client(writer)
    assert client.post(MENU, {"page": page.pk}).status_code == 404
    assert not MenuItem.objects.exists()
    assert MENU not in client.get(MAP).content.decode()  # ni s'ofereix


def test_a_button_changes_where_it_goes_and_keeps_its_text(admin):
    new(admin, "un"), new(admin, "dos")
    first = {"title": "Projecte", "body": "Text", "target": "/un/"}
    cards = {"kind": "project_cards", "items": [first, {"title": "Un altre"}]}
    section = {"kind": "section", "columns": [[], [{**to("/un/", "Dins"), "style": "primary"}]]}
    page = new(admin, "origen", section, cards, publish=False)
    client = admin_client(admin)
    assert connect(client, page, "/dos/", place="0.1.0").status_code == 200
    connect(client, page, "/dos/", place="1", field="items_0_target")
    connect(client, page, "/un/", place="1", field="items_1_target")  # encara no en tenia
    assert blocks_of(page)[0]["columns"][1] == [{**to("/dos/", "Dins"), "style": "primary"}]
    assert blocks_of(page)[1]["items"] == [
        {"title": "Projecte", "body": "Text", "target": "/dos/"},
        {"title": "Un altre", "target": "/un/"},
    ]


def test_the_change_goes_to_the_draft_and_is_undone_in_the_editor(admin):
    new(admin, "un"), new(admin, "dos")
    page = new(admin, "origen", to("/un/"))
    client = admin_client(admin)
    connect(client, page, "/dos/")
    assert blocks_of(page) == [to("/dos/")]
    assert pages.current_version(page).blocks == [to("/un/")]  # cal publicar-la
    client.post(reverse("administration:website_page_editor_action", args=[page.pk]),
                {"action": "undo", "revision": str(pages.draft_state(page)[1])})  # fmt: skip
    assert blocks_of(page) == [to("/un/")]


@pytest.mark.parametrize(
    ("data", "status"),
    [
        ({"target": "/no-hi-es/"}, 400),
        ({"target": "/retirada/"}, 400),
        ({"target": "https://exemple.cat/"}, 400),
        ({"target": ""}, 400),
        ({"target": "/un/", "revision": "0"}, 409),  # algú altre l'ha desada
        ({"target": "/un/", "place": "7"}, 409),
        ({"target": "/un/", "place": "x"}, 409),
        ({"target": "/un/", "field": "label"}, 409),
        ({"target": "/un/", "place": "1"}, 409),  # un text: els seus enllaços s'escriuen
        ({"target": "/un/", "place": "2"}, 409),  # un bloc compartit s'edita a l'editor
    ],
)
def test_what_cannot_be_connected_changes_nothing(admin, data, status):
    new(admin, "un"), pages.retire_page(new(admin, "retirada"), admin)
    shared = library.save_shared("Crida", to("/un/"), admin).shared
    content = [to("/dos/"), {"kind": "text", "body": "[a](/un/)"},
               {"kind": "shared", "shared": shared.pk}]  # fmt: skip
    page = new(admin, "origen", *content, publish=False)
    assert connect(admin_client(admin), page, **data).status_code == status
    assert blocks_of(page) == content


def test_a_button_needs_the_permission_of_its_page(admin, writer):
    new(admin, "un"), new(admin, "secreta", publish=False)
    mine, other = new(admin, "meva", to("/dos/")), new(admin, "aliena", to("/dos/"))
    PageEditor.objects.create(page=mine, account=writer)
    client = admin_client(writer)
    assert connect(client, other, "/un/").status_code == 404
    assert connect(client, mine, "/secreta/").status_code == 400  # ni que existeix
    assert connect(client, mine, "/un/").status_code == 200
    assert blocks_of(mine) == [to("/un/")] and blocks_of(other) == [to("/dos/")]


def test_everything_can_be_done_without_dragging(admin):
    target = new(admin, "un")
    page = new(admin, "origen", to("/un/"), block("text"))
    client = admin_client(admin)
    html = client.get(MAP).content.decode()
    assert f'name="page" value="{target.pk}"' in html and f'action="{MENU}"' in html
    assert reverse("administration:website_map_button", args=[page.pk]) in html
    assert '<option value="/un/">' in html


def test_each_account_remembers_where_it_puts_the_cards(admin, make_admin):  # noqa: F811
    page = new(admin, "un")
    key = f"pagina-{page.pk}"
    client = admin_client(admin)
    assert client.post(PLACE, {"card": key, "x": "120", "y": "40"}).status_code == 204
    client.post(PLACE, {"card": menus.MAIN, "x": "0", "y": "0"})
    client.post(PLACE, {"card": key, "x": "130", "y": "50"})
    assert MapLayout.objects.get().positions == {key: [130, 50], menus.MAIN: [0, 0]}
    assert 'data-x="130" data-y="50"' in client.get(MAP).content.decode()
    other = admin_client(make_admin(R.PRESIDENT))
    assert "data-x" not in other.get(MAP).content.decode()
    for bad in ({"card": "pagina-0", "x": "1", "y": "1"}, {"card": key, "x": "-1", "y": "1"},
                {"card": key, "x": "x", "y": "1"}, {"card": key}):  # fmt: skip
        assert client.post(PLACE, bad).status_code == 400
    assert client.post(PLACE, {"reset": "1"}).status_code == 302
    assert not MapLayout.objects.exists()


def test_the_place_of_a_card_needs_wp1a(make_admin):  # noqa: F811
    client = admin_client(make_admin(R.SECRETARY))
    assert client.post(PLACE, {"card": menus.MAIN, "x": "1", "y": "1"}).status_code == 404


def test_an_unfinished_button_is_offered_too(admin):
    page = new(admin, "origen", {"kind": "button", "label": "Buit"}, publish=False)
    link = link_map.build(admin)[f"pagina-{page.pk}"].links[0]
    assert (link.status, link.field, link.draft) == ("empty", "target", True)
