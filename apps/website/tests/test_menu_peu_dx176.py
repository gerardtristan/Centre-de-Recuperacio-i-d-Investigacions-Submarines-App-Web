"""T-DX-176: el menú «peu» surt al peu de la web pública, a sobre del text desat (design-system
§6.29). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import menus
from apps.website.models import Menu

pytestmark = pytest.mark.django_db


def test_the_footer_menu_is_in_the_public_footer(client, make_admin):  # noqa: F811
    president = make_admin(Role.Code.PRESIDENT)
    footer = Menu.objects.get_or_create(code=menus.FOOTER, defaults={"name": "Menú del peu"})[0]
    menus.save_item(
        None, actor=president, menu=footer, label="Avís inventat", url="https://exemple.cat/avis"
    )
    menus.save_item(None, actor=president, menu=footer, label="Grup sense adreça", url="")
    html = client.get(reverse("accounts:login")).content.decode()
    assert '<footer class="peu-public">' in html and 'class="peu-enllacos"' in html
    assert 'href="https://exemple.cat/avis" rel="noopener noreferrer">Avís inventat</a>' in html
    assert "Grup sense adreça" not in html


def test_without_links_or_text_there_is_no_footer(client):
    Menu.objects.filter(code=menus.FOOTER).delete()
    html = client.get(reverse("accounts:login")).content.decode()
    assert '<footer class="peu-public">' not in html
