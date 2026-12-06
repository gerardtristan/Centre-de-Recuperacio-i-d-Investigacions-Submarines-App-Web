"""T-DX-174, revisió del lot 3 (#637) amb les regles B, C i D (design-system §15): un principal i
la cel·la d'accions al menú (§T-DX-88), les pestanyes del selector de fotos desplaçables, i la
llista pública de notícies com el bloc «Notícies recents». Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import pages
from apps.website.tests.test_blocks_106 import block

pytestmark = pytest.mark.django_db


def test_the_menu_screen_has_one_primary_and_the_action_cell_without_label(make_admin):  # noqa: F811
    html = (
        admin_client(make_admin(Role.Code.PRESIDENT))
        .get(reverse("administration:website_menu"))
        .content.decode()
    )
    assert html.count("boto-principal") == 1
    assert '<td class="cel-accions">' in html and 'data-etiqueta="Acció"' not in html
    assert '<span class="visualment-amagat">Accions</span>' in html


def test_the_photo_tabs_scroll_sideways(make_admin):  # noqa: F811
    president = make_admin(Role.Code.PRESIDENT)
    page = pages.save_page(None, actor=president, slug="pestanyes", title="Pestanyes")[0]
    pages.save_draft(page, [block("image")], president)
    url = reverse("administration:website_page_editor", args=[page.pk]) + "?bloc=0"
    html = admin_client(president).get(url).content.decode()
    assert '<div class="pestanyes desplacable-x" role="tablist"' in html


def test_the_public_news_list_is_a_list_not_a_table(client):
    html = client.get(reverse("website:news_list")).content.decode()
    assert '<table class="taula">' not in html and "css/blocs-web.css" in html
    assert '<article class="blocs-pagina"' in html and "Encara no hi ha cap notícia." in html
