# ruff: noqa: F811 (les proves reben les fixtures importades)
"""ENC-178 (b), decisions 134 i 141 (RN-M07-29): «Fes-la servir a…». Cada destinació, amb el seu
permís, i la foto, comprovada en posar-la, en publicar-la i en servir-la. Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.activities.models import Activity
from apps.activities.tests.test_environment import env_outing, manager  # noqa: F401 (fixture)
from apps.core.models import AuditEntry
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import media, news, pages, photo_library, photo_placing, render
from apps.website.models import ActivityPhoto
from apps.website.tests.test_biblioteca_fotos_enc178 import (  # noqa: F401 (fixtures)
    PEOPLE,
    admin,
    client,
    images_on,
    only,
    url,
)
from apps.website.tests.test_biblioteca_usos_enc178 import uses_of
from apps.website.tests.test_media_07 import COMPLETE, _page, _photo
from apps.website.tests.test_photo_picker_30 import photos, ref  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
S = Activity.Status


@pytest.fixture
def outing(manager):
    """Una sortida que ara és a la web."""
    day = timezone.localdate() + datetime.timedelta(days=30)
    outing = env_outing(manager, status=S.OPEN, title="Sortida inventada")
    Activity.objects.filter(pk=outing.pk).update(
        published_at=timezone.now(), starts_on=day, ends_on=day
    )
    outing.refresh_from_db()
    return outing


@pytest.fixture
def places(admin, outing):
    item = news.save_news(None, actor=admin, title="Notícia inventada", slug="inventada", body="T",
                          date=datetime.date(2026, 5, 1))  # fmt: skip
    return {"pagina": _page(admin), "noticia": item, "activitat": outing}


def use(client, photo, kind, pk):
    return client.post(url("library_use", photo.key), {"desti": kind, "pk": pk})


def kinds(client, photo):
    response = client.get(url("library_use", photo.key))
    return [destination["kind"] for destination in response.context["destinations"]]


CODES = {"pagina": "website.pages", "noticia": "website.news", "activitat": "activities.manage"}


@pytest.mark.parametrize("kind", CODES)
def test_each_destination_asks_for_its_own_permission(make_admin, admin, places, kind):
    photo = _photo(admin, **COMPLETE)
    client = admin_client(only(make_admin, CODES[kind]))
    assert kinds(client, photo) == [kind]
    for other, target in places.items():
        expected = 302 if other == kind else 404
        assert use(client, photo, other, target.pk).status_code == expected, other
    # Qui només puja fotos (WP3) no la pot posar enlloc.
    client = admin_client(only(make_admin, "website.media"))
    assert kinds(client, photo) == []
    assert all(use(client, photo, k, t.pk).status_code == 404 for k, t in places.items())


@pytest.mark.parametrize("kind", CODES)
def test_an_unpublishable_photo_goes_nowhere(admin, client, places, kind):
    for photo in (_photo(admin), _photo(admin, **{**PEOPLE, "people_consent": False}),
                  _photo(admin, **PEOPLE, shows_minors=True)):  # fmt: skip
        assert kinds(client, photo) == []  # a la biblioteca hi és; servir-se'n, no
        assert use(client, photo, kind, places[kind].pk).status_code == 400
    places["noticia"].refresh_from_db()
    assert places["noticia"].image is None and not ActivityPhoto.objects.exists()
    assert pages.draft_state(places["pagina"])[0] == []


def test_in_a_page_it_is_a_draft_block_that_is_checked_again(admin, client, places, images_on):
    photo, page = _photo(admin, **PEOPLE), places["pagina"]
    pages.save_draft(page, [{"kind": "heading", "text": "Hola", "level": 2}], admin)
    response = use(client, photo, "pagina", page.pk)
    assert response["Location"] == url("page_editor", page.pk) + "?bloc=1"
    blocks = pages.draft_state(page)[0]
    assert blocks[1]["media"] == str(photo.key) and not page.versions.exists()
    file = reverse("website:media", args=[photo.key])
    assert client.get(file).status_code == 404  # un esborrany no publica cap foto
    pages.publish_draft(page, admin)
    assert client.get(file).status_code == 200
    photo_library.save(photo, actor=admin, people_consent=False)
    assert client.get(file).status_code == 404
    with pytest.raises(ValidationError):
        pages.publish_draft(page, admin)


def test_in_news_it_is_checked_again(admin, client, places, images_on):
    photo, item = _photo(admin, **PEOPLE), places["noticia"]
    use(client, photo, "noticia", item.pk)
    item.refresh_from_db()
    file = reverse("website:media", args=[photo.key])
    assert item.image == photo and client.get(file).status_code == 404
    news.publish(item, actor=admin)
    address = reverse("website:news_detail", args=[item.slug])
    assert file in client.get(address).content.decode() and client.get(file).status_code == 200
    photo_library.save(photo, actor=admin, people_consent=False)
    assert file not in client.get(address).content.decode()
    assert client.get(file).status_code == 404


def test_in_an_activity_it_shows_while_the_activity_and_the_photo_can(
    admin, client, outing, images_on
):
    photo = _photo(admin, **PEOPLE)
    use(client, photo, "activitat", outing.pk)
    address = reverse("activities:public_detail", args=[outing.pk])
    file = reverse("website:media", args=[photo.key])
    listed = {"kind": "upcoming_activities", "count": 5}

    def shown():
        (item,) = render._data(listed)["items"]
        pair = file in client.get(address).content.decode(), client.get(file).status_code == 200
        assert (item["photo"] is not None) is pair[0]
        return pair

    assert shown() == (True, True)
    assert [use.label for use in uses_of(photo, admin)] == ["Activitat «Sortida inventada»"]
    photo_library.save(photo, actor=admin, people_consent=False)
    assert shown() == (False, False)
    photo_library.save(photo, actor=admin, people_consent=True)
    Activity.objects.filter(pk=outing.pk).update(status=S.DRAFT)
    assert client.get(file).status_code == 404  # ja no és a la web


def test_the_photo_of_an_activity_is_replaced_and_taken_off(admin, client, outing, images_on):
    first, second = _photo(admin, **COMPLETE), _photo(admin, **COMPLETE)
    use(client, first, "activitat", outing.pk)
    use(client, second, "activitat", outing.pk)
    assert ActivityPhoto.objects.get().photo == second
    assert use(client, first, "treu", outing.pk).status_code == 404  # ja no hi és
    assert use(client, second, "treu", outing.pk).status_code == 302
    assert not ActivityPhoto.objects.exists()
    entries = AuditEntry.objects.filter(action=media.ACTION_CHANGED, field="activity")
    assert entries.count() == 3


def test_a_cancelled_activity_is_not_a_destination(admin, client, outing):
    photo = _photo(admin, **COMPLETE)
    Activity.objects.filter(pk=outing.pk).update(
        status=S.CANCELLED, cancellation_reason="Motiu inventat"
    )
    assert "activitat" not in kinds(client, photo)
    assert use(client, photo, "activitat", outing.pk).status_code == 404


def test_an_activity_photo_goes_only_to_pages(admin, client, photos, places):
    address = url("library_use", ref(photos["ok"]))
    response = client.get(address)
    assert [d["kind"] for d in response.context["destinations"]] == ["pagina"]
    assert client.post(address, {"desti": "pagina", "pk": places["pagina"].pk}).status_code == 302
    assert client.post(address, {"desti": "noticia", "pk": places["noticia"].pk}).status_code == 400
    for wrong in (ref(photos["no_consent"]), "activitat-999999", "no-existeix"):
        assert client.get(url("library_use", wrong)).status_code == 404


def test_the_service_checks_the_photo_by_itself(admin, places):
    bad = str(_photo(admin).key)
    for place in (photo_placing.in_news, photo_placing.in_activity):
        with pytest.raises(ValidationError):
            place(
                admin, bad, places["noticia" if place is photo_placing.in_news else "activitat"].pk
            )


@pytest.mark.parametrize("pk", ["", "x", "9" * 40])
def test_a_wrong_destination_says_so(admin, client, places, pk):
    response = use(client, _photo(admin, **COMPLETE), "pagina", pk)
    assert response.status_code == 400 and "Tria on la vols posar." in response.content.decode()


def test_a_list_of_activities_asks_once_for_all_the_photos(admin, outing, manager, images_on,
                                                          django_assert_num_queries):  # fmt: skip
    photo_placing.in_activity(admin, str(_photo(admin, **COMPLETE).key), outing.pk)
    with django_assert_num_queries(3):  # l'interruptor (dues) i totes les fotos
        assert set(render.activity_photos([outing.pk, 1, 2, 3])) == {outing.pk}
