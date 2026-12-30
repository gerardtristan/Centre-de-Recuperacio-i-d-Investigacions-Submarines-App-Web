"""Fotos de l'editor amb sessió (T-M07-30, T-DX-180): la miniatura del selector i les fotos de
l'esborrany a la vista prèvia, encara que no surtin publicades. Només WP1a o WP3, a
l'administració. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.activities import environment_photos
from apps.activities.tests.test_environment import env_outing, manager  # noqa: F401 (fixture)
from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import pages, render
from apps.website.tests.test_blocks_106 import block
from apps.website.tests.test_media_07 import COMPLETE, _photo
from apps.website.tests.test_photo_picker_30 import admin, photos, ref  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
R = Role.Code


def url(value) -> str:
    return reverse("administration:website_photo", args=[value])


def test_wp1a_sees_an_unpublished_library_photo_and_a_publishable_activity_one(admin, photos):  # noqa: F811
    asset = _photo(admin, **COMPLETE)
    client = admin_client(admin)
    response = client.get(url(str(asset.key)))
    assert response.status_code == 200 and response["X-Content-Type-Options"] == "nosniff"
    assert response["Content-Type"] in ("image/webp", "image/png")
    assert client.get(url(ref(photos["ok"]))).status_code == 200
    for value in (ref(photos["unmarked"]), "activitat-999999", "no-és-una-clau", "activitat-0"):
        assert client.get(url(value)).status_code == 404


def test_a_retired_activity_photo_is_not_found(admin, manager, photos):  # noqa: F811
    environment_photos.retire(photos["ok"], by=manager, reason="Motiu inventat")
    assert admin_client(admin).get(url(ref(photos["ok"]))).status_code == 404


def test_without_wp1a_or_wp3_not_found(make_admin, admin):  # noqa: F811
    asset = _photo(admin)  # amb AC7, només les publicables (ENC-178)
    assert admin_client(make_admin(R.TREASURER)).get(url(str(asset.key))).status_code == 404


def test_without_an_admin_session_goes_to_the_admin_entry(client, admin):  # noqa: F811
    asset = _photo(admin, **COMPLETE)
    response = client.get(url(str(asset.key)))
    assert response.status_code == 302 and "next=" in response["Location"]


def test_the_preview_shows_a_draft_photo_through_the_session_view(admin):  # noqa: F811
    Setting.objects.filter(key="website.public_images_enabled").update(initial_value=True)
    asset = _photo(admin, **COMPLETE)
    page = pages.save_page(None, actor=admin, slug="previa-inventada", title="Prèvia")[0]
    html = render.render_blocks([block("image", media=str(asset.key))], page, preview=True)
    assert url(str(asset.key)) in html
