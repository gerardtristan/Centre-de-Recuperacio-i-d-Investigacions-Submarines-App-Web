"""ENC-161 (RN-M07-28): amb les fotos de la web apagades, el diàleg de pujar avisa que la foto es
desa però no es veurà. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import pages

pytestmark = pytest.mark.django_db
NOTICE = "Les fotos de la web estan apagades"


@pytest.mark.parametrize(("enabled", "warns"), [(False, True), (True, False)])
def test_the_upload_dialog_warns_when_web_photos_are_off(make_admin, enabled, warns):  # noqa: F811
    Setting.objects.filter(key="website.public_images_enabled").update(initial_value=enabled)
    admin = make_admin(Role.Code.ADMINISTRATOR)
    page = pages.save_page(None, actor=admin, slug="avis-fotos", title="Inventada")[0]
    url = reverse("administration:website_page_editor", args=[page.pk])
    html = admin_client(admin).get(url).content.decode()
    assert "data-puja-foto" in html
    assert (NOTICE in html) is warns
