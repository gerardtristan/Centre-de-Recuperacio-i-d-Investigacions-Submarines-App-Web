"""ENC-030 (c): cap bloc que es pot afegir no deixa de sortir a la web (RN-M07-15 i 19; P-682 i
P-691). El bloc «Fitxer» es pinta amb els PDF encesos. Fitxers i dades inventades."""

import pytest
from django.urls import reverse

from apps.activities.models import Activity
from apps.activities.tests.helpers import an_outing
from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import media, pages, render, review
from apps.website.editor_forms import GROUPS, KINDS, BlockForm
from apps.website.models import PageDraft
from apps.website.tests.test_blocks_106 import VALID, block
from apps.website.tests.test_uploads_106 import PDF, picture, upload

pytestmark = pytest.mark.django_db
SWITCHES = {  # tipus → interruptor que el fa sortir
    "newsletter": "website.newsletter_enabled",
    "contact_form": "website.contact_enabled",
    "video": "website.youtube_enabled",
    "file": media.PDF_SWITCH,
}


def switch(key, on=True):
    Setting.objects.filter(key=key).update(initial_value=on)


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


@pytest.fixture
def page(admin):
    return pages.save_page(None, actor=admin, slug="documents-inventats", title="Documents")[0]


@pytest.fixture
def pdf(admin):
    switch(media.PDF_SWITCH)
    return upload(admin, "horari.pdf", PDF)


def offered(client, page):
    html = client.get(reverse("administration:website_page_editor", args=[page.pk]))
    return {k for k in KINDS if f'<option value="{k}">' in html.content.decode()}


def add(client, page, kind):
    client.post(reverse("administration:website_page_editor_action", args=[page.pk]),
                {"action": "add", "kind": kind, "index": "-1", "revision": "0"})  # fmt: skip
    draft = PageDraft.objects.filter(page=page).first()
    return [b["kind"] for b in draft.blocks] if draft else []


@pytest.mark.parametrize("kind", SWITCHES)
def test_a_block_that_does_not_come_out_cannot_be_added(admin, page, kind):
    client = admin_client(admin)
    assert kind not in offered(client, page) and add(client, page, kind) == []
    switch(SWITCHES[kind])
    assert kind in offered(client, page) and add(client, page, kind) == [kind]


@pytest.mark.parametrize("kind", ["section", "shared"])
def test_a_section_or_an_empty_shared_block_is_not_added_by_hand(admin, page, kind):
    client = admin_client(admin)
    assert kind not in offered(client, page) and add(client, page, kind) == []


def test_every_block_that_can_be_added_comes_out_when_filled(admin, page, pdf):
    for key in (*SWITCHES.values(), render.IMAGES):
        switch(key)
    outing = an_outing(admin, title="Sortida inventada")
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.OPEN)
    photo = str(upload(admin, "foto.jpg", picture(gps=False)).key)
    filled = {
        "image": {"media": photo}, "gallery": {"media": [photo, photo]},
        "carousel": {"media": [photo, photo]}, "map": {"media": photo},
        "image_text": {"media": photo}, "file": {"file": str(pdf.key)},
        "featured_trip": {"activity": outing.pk},
    }  # fmt: skip
    for kind in (k for _label, kinds in GROUPS for k in kinds):
        assert kind in VALID
        assert render.render_blocks([block(kind, **filled.get(kind, {}))], page).strip(), kind


def test_a_block_added_before_the_switch_went_off_is_kept_and_told(admin, page):
    blocks = [block("newsletter"), block("heading")]
    pages.save_draft(page, blocks, admin)
    warning = "El bloc «Subscripció al butlletí» no surt a la web"
    html = admin_client(admin).get(reverse("administration:website_page_editor", args=[page.pk]))
    assert warning in html.content.decode()
    switch(SWITCHES["newsletter"])
    assert not [w for w in review.review(page, blocks) if "no surt a la web" in w]


def test_the_photo_blocks_can_be_prepared_with_the_photos_off(admin, page):
    """Les pàgines es preparen abans d'encendre les fotos: s'afegeixen i el revisor ho diu."""
    assert "image" in offered(admin_client(admin), page)
    assert [w for w in review.review(page, [block("image")]) if "«Imatge» no surt a la web" in w]


def test_the_file_block_is_a_download_of_the_library_pdf(client, admin, page, pdf):
    """No cal encendre les fotos per servir un PDF, i un PDF retirat deixa de sortir."""
    pages.publish_page(page, [block("file", file=str(pdf.key))], admin)
    url = reverse("website:media", args=[pdf.key])
    assert f'href="{url}"' in client.get("/documents-inventats/").content.decode()
    response = client.get(url)
    assert response.status_code == 200
    assert response["Content-Disposition"].startswith("attachment")
    switch(media.PDF_SWITCH, on=False)
    assert client.get(url).status_code == 404
    assert "bloc-file" not in client.get("/documents-inventats/").content.decode()
    switch(media.PDF_SWITCH)
    media.retire(pdf, actor=admin, reason="Ja no val")
    assert "bloc-file" not in client.get("/documents-inventats/").content.decode()


def test_a_photo_is_not_served_with_only_the_pdfs_on(client, admin, page, pdf):
    switch(render.IMAGES)
    photo = upload(admin, "foto.jpg", picture(gps=False))
    pages.publish_page(page, [block("image", media=str(photo.key))], admin)
    url = reverse("website:media", args=[photo.key])
    assert client.get(url).status_code == 200
    switch(render.IMAGES, on=False)
    assert client.get(url).status_code == client.post(url).status_code == 404


def test_the_form_offers_the_pdfs_of_the_library_by_name(admin, pdf):
    photo = upload(admin, "foto.jpg", picture(gps=False))
    choices = dict(BlockForm("file").fields["file"].choices)
    assert choices[str(pdf.key)] == "Una barca" and str(photo.key) not in choices
