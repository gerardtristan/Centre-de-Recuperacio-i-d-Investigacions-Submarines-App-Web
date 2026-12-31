# ruff: noqa: F811 (les proves reben les fixtures importades)
"""ENC-178 (a), decisions 134 i 141 (RN-M07-29): pujar una foto a la biblioteca, canviar-ne les
dades i el consentiment, i les carpetes. El número de cada prova és el del criteri. Només dades i
imatges inventades."""

import datetime

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.urls import reverse

from apps.core.models import AuditEntry, Role, RolePermission
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import library, media, news, pages, photo_library
from apps.website.models import MediaAsset, MediaFolder, Page, PageEditor, Tutorial
from apps.website.tests.test_biblioteca_fotos_enc178 import (  # noqa: F401 (fixtures)
    PEOPLE,
    admin,
    client,
    images_on,
    only,
    url,
)
from apps.website.tests.test_media_07 import COMPLETE, PNG, _image, _page, _photo

pytestmark = pytest.mark.django_db


def details(**changes):
    return {
        "alt_text": "Una barca", "author": "Autora Inventada", "licence_note": "Cedida al club",
        "shows_people": "si", "people_consent": "on", "shows_minors": "no", **changes,
    }  # fmt: skip


def test_wp3_uploads_a_photo_with_folder_and_tags_and_can_complete_it_later(client):
    folder = MediaFolder.objects.create(name="Sortides")
    data = {"alt_text": "Una barca", "shows_people": "si", "folder": folder.pk,
            "tags": "Medes,  medes , Estiu 2026"}  # fmt: skip
    data["photo"] = SimpleUploadedFile("a.png", PNG)
    response = client.post(url("library_add"), data, follow=True)
    photo = MediaAsset.objects.get()
    assert response.context["photo"] == photo and photo.folder == folder
    assert [t.name for t in photo.tags.all()] == ["Estiu 2026", "medes"]
    assert photo.shows_minors is None and not photo.publishable  # és a la biblioteca, i prou
    client.post(url("library_photo", photo.key), details(folder=folder.pk, tags="MEDES"))
    photo.refresh_from_db()
    assert photo.publishable and [t.name for t in photo.tags.all()] == ["medes"]


def test_who_only_picks_opens_a_photo_and_changes_nothing(make_admin, admin):  # noqa: F811
    good, incomplete = _photo(admin, **COMPLETE), _photo(admin)
    folder = MediaFolder.objects.create(name="Una")
    client = admin_client(only(make_admin, "website.pages", "website.news", "activities.manage"))
    assert client.get(url("library_photo", good.key)).context["form"] is None
    assert client.get(url("library_photo", incomplete.key)).status_code == 404
    for name, args in (("library_add", ()), ("library_photo", (good.key,)),
                       ("library_folder_add", ()), ("library_folder", (folder.pk,))):  # fmt: skip
        assert client.post(url(name, *args), details(name="No")).status_code == 404, name
    good.refresh_from_db()
    assert good.publishable and MediaFolder.objects.get().name == "Una"


# --- P-1378 B (decisió 142): qui la va pujar, sense WP3, en corregeix tres camps ------------------

FIXED = {"alt_text": "Una barca blava", "author": "Autora Corregida", "licence_note": "CC BY 4.0"}


@pytest.fixture
def writer(make_admin):  # noqa: F811
    return only(make_admin, "website.pages")


def mine(writer, admin, **details):
    """Una foto que `writer` ha pujat des d'una pàgina."""
    file = SimpleUploadedFile("a.png", PNG)
    page = pages.save_page(None, actor=admin, slug="amb-fotos", title="Inventada")[0]
    data = {"alt_text": "Una varca", "author": "Autora Inventada", "licence_note": "Cedida",
            "shows_people": True, "people_consent": True, "shows_minors": False}  # fmt: skip
    return pages.upload_photo(page, file, writer, **{**data, **details})


def test_who_uploaded_it_corrects_three_fields_and_nothing_else(writer, admin):
    photo, client = mine(writer, admin), admin_client(writer)
    folder, address = MediaFolder.objects.create(name="Una"), url("library_photo", photo.key)
    page = client.get(address)
    assert list(page.context["form"].fields) == ["alt_text", "author", "licence_note"]
    assert "Retira la foto" not in page.content.decode()
    extra = {"shows_people": "no", "people_consent": "", "shows_minors": "si",
             "folder": folder.pk, "tags": "estiu", "status": "retired", "focal_x": "0",
             "credit": "Un altre"}  # fmt: skip
    kept = ("shows_people", "people_consent", "shows_minors", "folder", "status", "focal_x",
            "credit", "uploaded_by")  # fmt: skip
    before = [getattr(photo, name) for name in kept]
    assert client.post(address, {**FIXED, **extra}).status_code == 302
    photo.refresh_from_db()
    assert {name: getattr(photo, name) for name in FIXED} == FIXED
    assert [getattr(photo, name) for name in kept] == before and not photo.tags.exists()
    entries = AuditEntry.objects.filter(action=media.ACTION_CHANGED, actor_account=writer)
    assert set(entries.values_list("field", "old_value", "new_value")) == {
        ("alt_text", "Una varca", "Una barca blava"),
        ("author", "Autora Inventada", "Autora Corregida"),
        ("licence_note", "Cedida", "CC BY 4.0"),
    }


def test_who_uploaded_it_cannot_leave_it_unpublishable_retire_it_or_move_it(writer, admin):
    photo, client = mine(writer, admin), admin_client(writer)
    address = url("library_photo", photo.key)
    for name in ("alt_text", "licence_note"):
        assert client.post(address, {**FIXED, name: "  "}).status_code == 400
    retired = client.post(url("library_retire", photo.key), {"reason": "No", "confirmed": "on"})
    moved = client.post(url("library_move"), {"fotos": [str(photo.key)], "carpeta": "cap"})
    assert (retired.status_code, moved.status_code) == (404, 404)
    client.post(address, {**FIXED, "author": ""})  # sense autor, com en pujar-la (P-41)
    photo.refresh_from_db()
    assert photo.publishable and photo.author == media.unknown_author()


def test_a_photo_of_someone_else_is_not_found(writer, admin):
    photo, client = _photo(admin, **COMPLETE), admin_client(writer)
    address = url("library_photo", photo.key)
    assert client.get(address).context["form"] is None
    assert client.post(address, FIXED).status_code == 404
    with pytest.raises(Http404):
        photo_library.correct(photo, actor=writer, **FIXED)
    photo.refresh_from_db()
    assert photo.alt_text != FIXED["alt_text"]


def test_who_no_longer_edits_any_page_corrects_nothing(writer, admin):
    photo, client = mine(writer, admin), admin_client(writer)
    address = url("library_photo", photo.key)
    role = RolePermission.objects.filter(role__code=Role.Code.COMMUNICATIONS_MANAGER)
    role.update(scope=SCOPE_OWN_PAGES)  # només les assignades, i no en té cap
    assert client.post(address, FIXED).status_code == 404
    editor = PageEditor.objects.create(page=Page.objects.get(slug="amb-fotos"), account=writer)
    assert client.get(address).context["form"]
    editor.delete()
    role.update(permission_code="website.news", scope="all")  # encara pot obrir la biblioteca
    assert client.get(address).context["form"] is None
    assert client.post(address, FIXED).status_code == 404
    photo.refresh_from_db()
    assert photo.alt_text == "Una varca"


def test_without_consent_who_uploaded_it_no_longer_opens_it(writer, admin):
    photo = mine(writer, admin)
    photo_library.save(photo, actor=admin, people_consent=False)
    assert admin_client(writer).post(url("library_photo", photo.key), FIXED).status_code == 404


def test_the_photo_page_says_it_has_people_without_consent(client, admin):
    photo = _photo(admin, **COMPLETE, shows_people=True)
    html = client.get(url("library_photo", photo.key)).content.decode()
    assert "Persones, sense consentiment" in html and "No es pot publicar" in html


def everywhere(photo, admin) -> dict:
    """La foto, a cada destinació publicada. Torna el que en veu el públic."""
    key = str(photo.key)
    shared = library.save_shared("Compartit", {"kind": "image", "media": key}, admin)
    blocks = {
        "imatge": {"kind": "image", "media": key},
        "galeria": {"kind": "gallery", "media": [key, key]},
        "carrusel": {"kind": "carousel", "media": [key, key]},
        "imatge-text": {"kind": "image_text", "media": key, "body": "Text", "title": "T"},
        "compartit": {"kind": "shared", "shared": shared.shared_id},
    }
    found = {}
    for slug, block in blocks.items():
        page = _page(admin, f"foto-{slug}")
        pages.publish_page(page, [block], admin)
        found[slug] = reverse("website:page", args=[page.slug])
    item = news.save_news(None, actor=admin, title="Notícia", slug="noticia", body="Text",
                          date=datetime.date(2026, 5, 1), image=photo)  # fmt: skip
    news.publish(item, actor=admin)
    found["noticia"] = reverse("website:news_detail", args=["noticia"])
    Tutorial.objects.create(title="Pas a pas", slug="pas", steps="Un", image=photo, published=True)
    found["tutorial"] = reverse("website:tutorial", args=["pas"])
    return found


def test_criterion_3_consent_off_takes_it_off_the_web_at_once(admin, client, images_on):
    photo = _photo(admin, **PEOPLE)
    places = everywhere(photo, admin)
    file = reverse("website:media", args=[photo.key])
    public = type(client)()
    assert public.get(file).status_code == 200
    for name, address in places.items():
        assert file in public.get(address).content.decode(), name
    response = client.post(url("library_photo", photo.key), details(people_consent=""), follow=True)
    assert "ja no es veu enlloc de la web" in response.content.decode()
    assert public.get(file).status_code == 404 and public.get(f"{file}?w=480").status_code == 404
    for name, address in places.items():
        page = public.get(address)
        assert page.status_code == 200 and file not in page.content.decode(), name


def test_criteria_2_and_5_folders_never_touch_addresses_pages_or_photos(admin, client, images_on):
    photo = _photo(admin, **COMPLETE)
    page = _page(admin)
    pages.publish_page(page, _image(photo), admin)
    address, file = (
        reverse("website:page", args=[page.slug]),
        reverse("website:media", args=[photo.key]),
    )

    public = type(client)()

    def shown():  # sense el que canvia a cada petició
        return public.get(address).content.split(b"<main")[1].split(b"</main>")[0]

    before = shown()
    assert file.encode() in before
    client.post(url("library_folder_add"), {"name": "  Medes   2026 "})
    folder = MediaFolder.objects.get(name="Medes 2026")
    assert client.post(url("library_folder_add"), {"name": "MEDES 2026"}).status_code == 200
    assert MediaFolder.objects.count() == 1  # el mateix nom, no
    photo_library.save(photo, actor=admin, folder=folder)
    entry = AuditEntry.objects.get(action=media.ACTION_CHANGED, field="folder")
    assert (entry.old_value, entry.new_value) == (None, folder.pk)
    assert client.get(file).status_code == 200 and shown() == before
    client.post(url("library_folder", folder.pk), {"name": "Medes"})
    client.post(url("library_folder", folder.pk), {"accio": "esborra"})
    photo.refresh_from_db()
    assert not MediaFolder.objects.exists() and photo.folder is None and photo.publishable
    assert client.get(file).status_code == 200 and shown() == before
    entry = AuditEntry.objects.get(field="name", target_type="website.mediafolder")
    assert (entry.old_value, entry.details) == ("Medes", {"photos": 1})


def test_another_author_is_no_longer_the_linked_person(admin):
    photo = _photo(admin, author_person=admin.person, licence_note="Cedida")
    assert photo_library.save(photo, actor=admin, author=photo.author).author_person
    assert photo_library.save(photo, actor=admin, author="Una altra").author_person is None
