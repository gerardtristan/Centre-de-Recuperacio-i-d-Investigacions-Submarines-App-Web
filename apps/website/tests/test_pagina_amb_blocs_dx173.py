"""T-DX-173: la pàgina publicada i la vista prèvia fan servir la columna dels blocs (design-system
§6.27): `blocs-web.css`, `blocs-pagina` i l'accent de la pàgina. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import pages
from apps.website.tests.test_public_pages_05 import TEXT, a_page, editor  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db


def test_the_published_page_uses_the_block_column_and_its_accent(client, editor):  # noqa: F811
    page = a_page(editor)
    pages.publish_page(page, TEXT, editor, look={"accent": "mari"})
    html = client.get(f"/{page.slug}/").content.decode()
    assert "css/blocs-web.css" in html
    assert '<article class="blocs-pagina pagina-accent-mari pagina-lletra-club' in html


def test_the_preview_uses_the_same_column(editor):  # noqa: F811
    page = a_page(editor)
    pages.save_draft(page, TEXT, editor, {"accent": "info"})
    url = reverse("administration:website_page_preview", args=[page.pk])
    html = admin_client(editor).get(url).content.decode()
    assert "css/blocs-web.css" in html and 'class="blocs-pagina pagina-accent-info ' in html
    assert "<div data-bloc=" in html
