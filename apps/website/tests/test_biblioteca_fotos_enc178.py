"""ENC-178 (a), decisions 134 i 141 (RN-M07-29): la biblioteca de fotos, amb carpetes, etiquetes i
cercador. Ser-hi no vol dir que es pugui publicar. Només dades i imatges inventades."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core.models import AuditEntry, Role, RolePermission, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import pages, render
from apps.website.models import MediaAsset, MediaFolder, MediaTag
from apps.website.tests.test_media_07 import COMPLETE, _image, _page, _photo

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:website_library")
PEOPLE = {**COMPLETE, "shows_people": True, "people_consent": True}


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def client(admin):
    return admin_client(admin)


@pytest.fixture
def images_on():
    Setting.objects.filter(key=render.IMAGES).update(initial_value=True)


def only(make_admin, *codes):  # noqa: F811
    """Un compte amb només aquests permisos."""
    role = Role.objects.get(code=R.COMMUNICATIONS_MANAGER)
    RolePermission.objects.filter(role=role).delete()
    for code in codes:
        RolePermission.objects.create(role=role, permission_code=code, scope="all")
    return make_admin(R.COMMUNICATIONS_MANAGER)


def url(name, *args):
    return reverse(f"administration:website_{name}", args=args)


def names(response):
    assert response.status_code == 200
    return [photo.alt_text for photo in response.context["listing"].page]


def test_who_edits_only_picks_and_sees_the_publishable_ones(make_admin, admin):  # noqa: F811
    good, incomplete = _photo(admin, **COMPLETE), _photo(admin)
    for code in ("website.pages", "website.news", "activities.manage"):
        client = admin_client(only(make_admin, code))
        response = client.get(LIST)
        assert list(response.context["listing"].page) == [good]
        assert not response.context["can_manage"]
        assert client.get(url("photo", good.key)).status_code == 200
        if code != "website.pages":  # la miniatura de l'editor ja la veia qui té WP1a (T-DX-180)
            assert client.get(url("photo", incomplete.key)).status_code == 404
    nobody = admin_client(only(make_admin, "website.help"))
    assert nobody.get(LIST).status_code == 404
    assert nobody.get(url("photo", good.key)).status_code == 404


@pytest.fixture
def three(admin):
    folder = MediaFolder.objects.create(name="Núvol i mar")
    photos = {}
    for alt, author in (("Una gorgònia", "Bet"), ("Una barca", "Àlex"), ("El port", "Bet")):
        photo = _photo(admin, author=author, licence_note="Cedida")
        MediaAsset.objects.filter(pk=photo.pk).update(alt_text=alt)
        photos[alt] = photo
    MediaAsset.objects.filter(alt_text="El port").update(folder=folder)
    photos["El port"].tags.set(MediaTag.objects.create(name=name) for name in ("Medes", "Estiu"))
    return photos


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("GORGONIA", ["Una gorgònia"]),
        ("alex", ["Una barca"]),
        ("nuvol", ["El port"]),
        ("estiu medes bet", ["El port"]),  # dues etiquetes i l'autor
        ("una", ["Una barca", "Una gorgònia"]),
        ("res", []),
    ],
)
def test_the_search_finds_and_its_text_stays_out_of_the_address(client, three, text, expected):
    response = client.post(LIST, {"q": text, "ordre": "-data"}, headers={"HX-Request": "true"})
    assert sorted(names(response)) == expected
    assert response["HX-Replace-Url"] == LIST and "no-store" in response["Cache-Control"]
    assert not AuditEntry.objects.filter(details__icontains=text).exists()
    assert len(names(client.get(LIST, {"q": text}))) == 3  # a l'adreça no fa res


def test_the_folders_and_tags_filter_and_count(client, three):
    photo = three["El port"]
    tag = photo.tags.get(name="Medes")
    folder = photo.folder_id or MediaAsset.objects.get(pk=photo.pk).folder_id
    assert names(client.get(LIST, {"carpeta": folder})) == ["El port"]
    assert len(names(client.get(LIST, {"carpeta": "cap"}))) == 2
    assert names(client.get(LIST, {"etiqueta": tag.pk})) == ["El port"]
    assert len(names(client.get(LIST, {"carpeta": "999", "etiqueta": "x"}))) == 3
    assert [total for _v, _n, total in client.get(LIST).context["folders"]] == [3, 2, 1]


@pytest.mark.parametrize(
    ("answers", "text", "ok"),
    [
        ({"shows_people": False}, "No s'hi veuen persones", True),
        ({"shows_people": True, "people_consent": True}, "Persones, amb consentiment", True),
        ({"shows_people": True}, "Persones, sense consentiment", False),
        ({"shows_people": True, "people_consent": True, "shows_minors": True},
         "Hi surten menors, amb consentiment", False),
        ({"shows_people": True, "shows_minors": None},
         "Persones, sense consentiment; no diu si hi ha menors", False),
    ],
)  # fmt: skip
def test_each_photo_says_people_minors_and_consent(client, admin, answers, text, ok):
    _photo(admin, **COMPLETE, **answers)
    html = client.get(LIST).content.decode().replace("&#x27;", "'")
    assert text in html
    assert ("No es pot publicar" not in html) is ok


def test_the_list_does_not_query_more_with_more_photos(admin, client):
    def queries():
        with CaptureQueriesContext(connection) as found:
            assert client.get(LIST).status_code == 200
        return len(found)

    folder = MediaFolder.objects.create(name="Una")
    page = _page(admin)
    first = _photo(admin, folder=folder, **COMPLETE)
    pages.save_draft(page, _image(first), admin)
    client.get(LIST)
    before = queries()
    more = [_photo(admin, folder=folder, **PEOPLE) for _ in range(8)]
    tags = [MediaTag.objects.create(name=name) for name in "AB"]
    for photo in more:
        photo.tags.set(tags)
    pages.save_draft(page, [_image(photo)[0] for photo in more], admin)
    assert queries() == before
