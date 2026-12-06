"""Fotos d'activitat a la web pública (T-M07-30, el que quedava del carril E; RN-M07-22): una foto
del 02 triada en un bloc (`activitat-<n>`) o la d'«Activitats fetes» es pinta amb la seva vista
pública, que el 02 torna a comprovar a cada petició. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.activities import environment_photos
from apps.activities.tests.test_environment import env_outing, manager  # noqa: F401 (fixture)
from apps.core import files
from apps.core.models import PrivateFile, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import pages, render
from apps.website.tests.test_blocks_106 import block
from apps.website.tests.test_photo_picker_30 import admin, photos, ref  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
IMAGES = "website.public_images_enabled"


def images_on():
    Setting.objects.filter(key=IMAGES).update(initial_value=True)


def url(photo) -> str:
    return reverse("website:activity_photo", args=[photo.pk])


def test_a_publishable_photo_is_served_and_a_retired_one_is_not_found(client, manager, photos):  # noqa: F811
    images_on()
    response = client.get(url(photos["ok"]))
    assert response.status_code == 200 and response["X-Content-Type-Options"] == "nosniff"
    assert response["Content-Type"] == photos["ok"].content_type
    assert response.content[:4] in (b"\x89PNG", b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xdb")
    assert "no-cache" in response["Cache-Control"] or "max-age=0" in response["Cache-Control"]
    environment_photos.retire(photos["ok"], by=manager, reason="Motiu inventat")
    assert client.get(url(photos["ok"])).status_code == 404


def test_never_one_that_is_not_publishable_nor_with_the_switches_off(client, photos):  # noqa: F811
    images_on()
    for name in ("unmarked", "no_consent"):
        assert client.get(url(photos[name])).status_code == 404
    assert client.get(reverse("website:activity_photo", args=[999999])).status_code == 404
    Setting.objects.filter(key=IMAGES).update(initial_value=False)
    assert client.get(url(photos["ok"])).status_code == 404
    images_on()
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=False)  # P-41
    assert client.get(url(photos["ok"])).status_code == 404


def test_a_block_with_an_activity_photo_paints_it_on_the_public_page(client, admin, photos):  # noqa: F811
    images_on()
    page = pages.save_page(None, actor=admin, slug="fotos-inventada", title="Fotos")[0]
    pages.publish_page(page, [block("image", media=ref(photos["ok"]))], admin)
    html = client.get("/fotos-inventada/").content.decode()
    assert f'src="{url(photos["ok"])}"' in html
    # A la vista prèvia de l'esborrany també.
    assert url(photos["ok"]) in render.render_blocks(
        [block("image", media=ref(photos["ok"]))], page, preview=True
    )


def test_past_activities_bring_the_photo_only_with_images_on(photos):  # noqa: F811
    items = render._data(block("past_activities", count=5))["items"]
    assert items and items[0]["photo"] is None
    images_on()
    (item,) = render._data(block("past_activities", count=5))["items"]
    assert item["photo"].url in {url(photos["ok"]), url(photos["consent"])}
    assert item["photo"].alt_text


def test_the_core_only_opens_publishable_kinds_for_the_public(photos):  # noqa: F811
    other = PrivateFile(kind=PrivateFile.Kind.EXPENSE_INVOICE)
    with pytest.raises(ValueError):
        files.open_published(other)
