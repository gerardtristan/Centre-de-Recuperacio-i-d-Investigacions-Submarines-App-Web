"""Menú «Activitats» cap a la llista del 02 i àncores del bloc de títol (T-M07-39, decisió 109;
P-751 B i P-720 A). Només dades inventades."""

import importlib

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import blocks, initial_pages, menus, pages, render
from apps.website.editor_forms import BlockForm
from apps.website.models import MenuItem, Page, PageDraft
from apps.website.tests.test_blocks_106 import block

pytestmark = pytest.mark.django_db


def migration():
    return importlib.import_module("apps.website.migrations.0033_menu_activitats_ancores")


TEXT = [{"kind": "text", "body": "Cartells inventats."}]


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def anchors(slug="inici"):
    return [b.get("anchor") for b in PageDraft.objects.get(page__slug=slug).blocks]


# Àncora del bloc de títol (P-720 A)


@pytest.mark.parametrize("value", ["qui-som", "serveis", "on-som-2026"])
def test_a_valid_anchor_is_saved_and_painted_as_the_id(value, admin):
    page = pages.save_page(None, actor=admin, slug="ancores-inventades", title="Àncores")[0]
    for kind in ("heading", "image_text"):
        blocks.validate([block(kind, anchor=value)], publishing=True)
    html = render.render_blocks([block("heading", anchor=value)], page)
    assert f'id="{value}"' in html


@pytest.mark.parametrize("value", ["Qui-Som", "qui som", "àncora", "qui_som", "#qui-som", 7])
def test_an_anchor_out_of_format_is_rejected(value):
    with pytest.raises(ValidationError):
        blocks.validate([block("heading", anchor=value)], publishing=False)


def test_the_form_says_in_catalan_what_an_anchor_can_have():
    form = BlockForm("heading", {"text": "Qui som", "level": "2", "anchor": "Qui Som"})
    assert not form.is_valid()
    assert "lletres minúscules" in str(form.errors["anchor"])
    good = BlockForm("heading", {"text": "Qui som", "level": "2", "anchor": "qui-som"})
    assert good.is_valid() and good.to_block({})["anchor"] == "qui-som"


def test_an_anchor_is_unique_in_the_page_also_inside_a_section():
    twice = [block("heading", anchor="serveis"),
             block("section", columns=[[block("heading", level=3, anchor="serveis")]])]  # fmt: skip
    with pytest.raises(ValidationError, match="serveis"):
        blocks.validate(twice, publishing=False)
    blocks.validate([block("heading", anchor="serveis"), block("heading")], publishing=False)


# Pàgines inicials (P-751 B)


def test_activitats_goes_to_the_02_list_and_the_gallery_is_in_mes(admin, client):
    initial_pages.load(admin)
    activitats = MenuItem.objects.get(menu__code="principal", label="Activitats")
    assert activitats.url == "/activitats/" and activitats.page is None
    gallery = Page.objects.get(slug="galeria-d-activitats")
    pages.publish_page(gallery, TEXT, admin, "Primera")
    assert client.get("/galeria-d-activitats/").status_code == 200
    more = menus.public_menu()["more"]
    assert ("Galeria d'activitats", gallery.pk) in [(i.label, i.page_id) for i in more]
    assert anchors()[:5] == ["qui-som", "serveis", None, None, "on-som"]


# Migració de dades per a les bases que ja tenien les pàgines inicials


def old_initial(admin):
    """El que la T-M07-37 deixava: «Activitats» cap a la galeria i cap àncora."""
    initial_pages.load(admin)
    gallery = Page.objects.get(slug="galeria-d-activitats")
    MenuItem.objects.filter(label="Galeria d'activitats").delete()
    MenuItem.objects.filter(label="Activitats").update(page=gallery, url="")
    draft = PageDraft.objects.get(page__slug="inici")
    draft.blocks = [{k: v for k, v in b.items() if k != "anchor"} for b in draft.blocks]
    draft.save()
    return gallery, draft


def test_the_migration_changes_what_is_still_initial_and_goes_back(admin):
    gallery, draft = old_initial(admin)
    migration().forward(django_apps, None)
    activitats = MenuItem.objects.get(label="Activitats")
    assert activitats.url == "/activitats/" and activitats.page is None
    added = MenuItem.objects.get(label="Galeria d'activitats")
    assert added.page == gallery and added.order == 16
    assert anchors()[:5] == ["qui-som", "serveis", None, None, "on-som"]
    assert PageDraft.objects.get(pk=draft.pk).revision == draft.revision + 1
    migration().forward(django_apps, None)  # una segona vegada no hi fa res
    assert MenuItem.objects.filter(label="Galeria d'activitats").count() == 1
    migration().backward(django_apps, None)
    activitats.refresh_from_db()
    assert activitats.page == gallery and activitats.url == ""
    assert not MenuItem.objects.filter(label="Galeria d'activitats").exists()
    assert not any(anchors())


def test_the_migration_does_not_step_on_what_an_editor_changed(admin):
    gallery, draft = old_initial(admin)
    MenuItem.objects.filter(label="Activitats").update(label="Sortides")
    draft.blocks[1]["text"] = "Què fem (canviat)"
    draft.blocks[4]["anchor"] = "mapa"
    draft.save()
    migration().forward(django_apps, None)
    assert MenuItem.objects.get(label="Sortides").page == gallery
    assert not MenuItem.objects.filter(label="Galeria d'activitats").exists()
    assert anchors()[:5] == ["qui-som", None, None, None, "mapa"]
    migration().backward(django_apps, None)
    assert anchors()[:5] == [None, None, None, None, "mapa"]


def test_the_migration_does_nothing_without_the_initial_pages():
    migration().forward(django_apps, None)
    migration().backward(django_apps, None)
    assert not MenuItem.objects.filter(label="Galeria d'activitats").exists()
