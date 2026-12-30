# ruff: noqa: F811 (les proves reben les fixtures importades)
"""ENC-178 (b), decisió 134 (RN-M07-29): moure moltes fotos alhora i desfer-ho. Només dades i
imatges inventades."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core.models import AuditEntry
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import media, pages, photo_library
from apps.website.models import MediaAsset, MediaFolder
from apps.website.tests.test_biblioteca_fotos_enc178 import (  # noqa: F401 (fixtures)
    LIST,
    admin,
    client,
    images_on,
    only,
    url,
)
from apps.website.tests.test_media_07 import COMPLETE, _image, _page, _photo

pytestmark = pytest.mark.django_db


@pytest.fixture
def folders():
    return [MediaFolder.objects.create(name=name) for name in ("Medes", "Curs")]


def many(admin, number, folder=None):
    """Fotos sense fitxer: moure-les no l'obre mai."""
    return MediaAsset.objects.bulk_create(
        MediaAsset(storage_key=f"inventada-{folder}-{n}", content_type="image/png", size_bytes=1,
                   alt_text=f"Foto {n}", shows_people=False, uploaded_by=admin, folder=folder)
        for n in range(number)
    )  # fmt: skip


def move(client, photos, folder, origin=""):
    data = {"photos": [str(photo.key) for photo in photos], "folder": folder, "origen": origin}
    return client.post(url("library_move"), data, follow=True)


def test_criterion_4_fifty_photos_move_in_one_action_and_it_can_be_undone(admin, client, folders):
    medes, curs = folders
    photos = many(admin, 30, medes) + many(admin, 20)
    with CaptureQueriesContext(connection) as found:
        response = move(client, photos, curs.pk, medes.pk)
    updates = [q for q in found if q["sql"].startswith('UPDATE "website_mediaasset"')]
    assert len(updates) == 1 and curs.photos.count() == 50
    assert response.redirect_chain[0][0] == f"{LIST}?carpeta={medes.pk}"
    html = response.content.decode()
    assert "50 fotos mogudes." in html and "Desfés l'últim moviment" in html
    (entry,) = AuditEntry.objects.filter(action=media.ACTION_CHANGED, field="folder")
    assert len(entry.old_value) == 50 and entry.new_value == curs.pk

    response = client.post(url("library_undo"), follow=True)
    assert "50 fotos tornen a la seva carpeta." in response.content.decode()
    assert (medes.photos.count(), curs.photos.count()) == (30, 0)
    assert MediaAsset.objects.filter(folder=None).count() == 20
    assert (
        "No hi ha res per desfer." in client.post(url("library_undo"), follow=True).content.decode()
    )


def test_undo_leaves_what_someone_else_changed_and_a_folder_that_is_gone(admin, client, folders):
    medes, curs = folders
    kept, moved, retired = many(admin, 3, medes)
    move(client, [kept, moved, retired], curs.pk)
    photo_library.save(moved, actor=admin, folder=None)
    media.retire(retired, actor=admin, reason="Prova")
    photo_library.delete_folder(medes, actor=admin)
    html = client.post(url("library_undo"), follow=True).content.decode()
    assert "1 foto torna a la seva carpeta. 2 no, perquè" in html
    for photo, folder in ((kept, None), (moved, None), (retired, curs)):
        photo.refresh_from_db()
        assert photo.folder == folder


def test_moving_to_where_they_are_or_with_nothing_chosen_does_nothing(admin, client, folders):
    medes, _curs = folders
    photos = many(admin, 2, medes)
    move(client, photos, medes.pk)
    assert client.post(url("library_undo"), follow=True).context["moved"] is False
    assert "Tria alguna foto." in move(client, [], medes.pk).content.decode()
    assert "Tria la carpeta" in move(client, photos, "").content.decode()
    move(client, photos, "999999")
    assert medes.photos.count() == 2
    assert not AuditEntry.objects.filter(field="folder").exists()


def test_only_wp3_moves_and_undoes(make_admin, admin, folders):
    photo = _photo(admin, **COMPLETE)
    client = admin_client(only(make_admin, "website.pages", "website.news", "activities.manage"))
    assert "fotos-mou" not in client.get(LIST).content.decode()
    data = {"photos": [str(photo.key)], "folder": folders[0].pk}
    assert client.post(url("library_move"), data).status_code == 404
    assert client.post(url("library_undo")).status_code == 404
    assert folders[0].photos.count() == 0


def test_criterion_5_moving_changes_no_address_and_no_page(admin, client, images_on, folders):
    photo, page = _photo(admin, **COMPLETE), _page(admin)
    pages.publish_page(page, _image(photo), admin)
    file = reverse("website:media", args=[photo.key])
    move(client, [photo], folders[0].pk)
    assert client.get(file).status_code == 200
    assert file in client.get(reverse("website:page", args=[page.slug])).content.decode()
    assert page.versions.count() == 1
