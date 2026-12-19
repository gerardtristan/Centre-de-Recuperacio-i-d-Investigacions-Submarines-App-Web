"""T-DX-314 (document del propietari, p. 4): l'inici de l'administració porta les entrades com a
botons i, si el compte només té entrades soltes (el Dashboard), no diu que no té accés a res.
Només dades inventades."""

import re

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

pytestmark = pytest.mark.django_db


def test_the_entries_are_buttons_not_plain_links(make_admin):  # noqa: F811
    html = admin_client(make_admin(Role.Code.ADMINISTRATOR)).get(reverse("administration:home"))
    html = html.content.decode()
    cards = html[html.index('class="graella-targetes inici-admin"') :]
    links = re.findall(r'<a class="([^"]*)" href="/gestio/[^"]*">', cards.split("</aside>")[0])
    assert links, "l'inici ha de tenir entrades"
    assert all("boto" in classes.split() for classes in links)
    assert "inici-admin-botons" in cards and 'class="enllacos"' not in cards


def test_an_account_with_only_the_dashboard_is_not_told_it_has_no_access(make_admin):  # noqa: F811
    client = admin_client(make_admin(Role.Code.HISTORY_DEPARTMENT))
    html = client.get(reverse("administration:home"))
    html = html.content.decode()
    assert "encara no té accés a cap secció" not in html
    main = html[html.index('id="contingut"') :]
    assert f'href="{reverse("administration:dashboard")}"' in main


def test_an_account_without_any_entry_is_still_told_so(make_admin):  # noqa: F811
    html = admin_client(make_admin(Role.Code.SHOP_MANAGER)).get(reverse("administration:home"))
    assert "encara no té accés a cap secció" in html.content.decode()
