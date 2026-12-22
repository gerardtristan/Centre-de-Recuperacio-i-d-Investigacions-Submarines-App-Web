"""P-1202 = A (decisió 123; T-M07-20a): els blocs compartits demanen WP9 (`website.chrome`), com
diu la matriu, i no WP1a. Avui els rols inicials tenen tots dos; aquí se'n treu un a la prova.
Només dades inventades."""

import pytest
from django.http import Http404
from django.urls import reverse

from apps.core.models import Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import library, menus, pages
from apps.website.models import PageDraft, SharedBlock
from apps.website.tests.test_library_20a import H1, H2, admin, page, post  # noqa: F401

pytestmark = pytest.mark.django_db


def drop(code):
    RolePermission.objects.filter(role__code=Role.Code.ADMINISTRATOR,
                                  permission_code=code).delete()  # fmt: skip


def test_without_wp9_no_shared_block_is_made_or_changed(page, admin):  # noqa: F811
    shared = library.save_shared("Comú (inventat)", H1, admin).shared
    drop(menus.PERMISSION)
    with pytest.raises(Http404):
        library.save_shared("Un altre (inventat)", H2, admin)
    with pytest.raises(Http404):
        library.save_shared(shared, H2, admin)
    client = admin_client(admin)
    response = post(client, page, {"action": "make_shared", "name": "Títol", "index": "1"})
    assert response.status_code == 404
    assert list(SharedBlock.objects.values_list("name", flat=True)) == ["Comú (inventat)"]
    assert PageDraft.objects.get(page=page).blocks == [H1, H2]
    editor = client.get(reverse("administration:website_page_editor", args=[page.pk]))
    assert "Fes-lo compartit" not in editor.content.decode()


def test_wp9_without_wp1a_can_change_a_shared_block(admin):  # noqa: F811
    drop(pages.PERMISSION)
    assert library.save_shared("Comú (inventat)", H1, admin).number == 1
