"""T-DX-314 (document del propietari, p. 4): si el compte només té entrades soltes (el Dashboard),
l'inici de l'administració no diu que no té accés a res. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

pytestmark = pytest.mark.django_db


def test_an_account_with_only_the_dashboard_is_not_told_it_has_no_access(make_admin):  # noqa: F811
    client = admin_client(make_admin(Role.Code.HISTORY_DEPARTMENT))
    html = client.get(reverse("administration:home"))
    html = html.content.decode()
    assert "encara no té accés a cap secció" not in html


def test_an_account_without_any_entry_is_still_told_so(make_admin):  # noqa: F811
    html = admin_client(make_admin(Role.Code.SHOP_MANAGER)).get(reverse("administration:home"))
    assert "encara no té accés a cap secció" in html.content.decode()
