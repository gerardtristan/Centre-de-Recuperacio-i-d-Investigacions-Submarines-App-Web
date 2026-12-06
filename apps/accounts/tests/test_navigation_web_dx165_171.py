"""T-DX-165 i T-DX-171: «Activitats destacades» (WP1a amb l'abast «Sí») i «Menú, capçalera i peu»
(WP9) al grup «Web pública» del menú de l'administració. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website.tests.test_page_scope_26b import scoped  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
FEATURED = f'href="{reverse("administration:website_featured")}"'
MENU = f'href="{reverse("administration:website_menu")}"'


def test_the_president_sees_both_entries(make_admin):  # noqa: F811
    html = admin_client(make_admin(Role.Code.PRESIDENT)).get(reverse("administration:home"))
    html = html.content.decode()
    assert FEATURED in html and "Activitats destacades" in html
    assert MENU in html and "Menú, capçalera i peu" in html


def test_a_per_page_account_does_not_see_the_featured_entry(scoped):  # noqa: F811
    html = admin_client(scoped).get(reverse("administration:home")).content.decode()
    assert FEATURED not in html
    assert admin_client(scoped).get(reverse("administration:website_featured")).status_code == 404
