# ruff: noqa: F811 (les proves reben les fixtures importades)
"""ENC-178 (a), decisions 134 i 141 (RN-M07-29): on es fa servir cada foto, retirar-la amb avís, i
la comprovació a cada pas. El número de cada prova és el del criteri. Només dades i imatges
inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.utils import timezone

from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import library, media, news, pages, photo_library, photo_uses, schedule
from apps.website.editor_forms import BlockForm, with_photo
from apps.website.models import MediaAsset, NewsItem
from apps.website.news_admin_views import NewsForm
from apps.website.tests.test_biblioteca_fitxa_enc178 import everywhere
from apps.website.tests.test_biblioteca_fotos_enc178 import (  # noqa: F401 (fixtures)
    LIST,
    PEOPLE,
    admin,
    client,
    names,
    only,
    url,
)
from apps.website.tests.test_media_07 import COMPLETE, _image, _page, _photo

pytestmark = pytest.mark.django_db


def uses_of(photo, account):
    return photo_uses.uses([str(photo.key)], account)[str(photo.key)]


def test_being_in_the_library_is_not_enough_at_any_step(admin):
    """L'ordre del propietari: el servidor ho torna a comprovar en triar-la, en publicar-la, en
    programar-la, quan arriba l'hora i en servir-la."""
    photo, page = _photo(admin, **PEOPLE), _page(admin)
    pages.save_draft(page, _image(photo), admin)
    when = timezone.now() + datetime.timedelta(hours=1)
    planned = schedule.schedule(page, "publish", when, admin)
    draft = news.save_news(None, actor=admin, title="N", slug="n", body="T", image=photo,
                           date=datetime.date(2026, 5, 1))  # fmt: skip
    photo_library.save(photo, actor=admin, people_consent=False)

    ref = str(photo.key)
    assert not BlockForm("image", {"media": ref, "width": "normal"}).is_valid()
    assert photo.pk not in NewsForm().fields["image"].queryset.values_list("pk", flat=True)
    for refused in (
        lambda: with_photo({"kind": "image"}, "media", None, ref),
        lambda: pages.publish_draft(page, admin),
        lambda: schedule.schedule(page, "publish", when, admin),
        lambda: news.publish(draft, actor=admin),
    ):
        with pytest.raises(ValidationError):
            refused()
    schedule.run_due(when + datetime.timedelta(minutes=1))
    planned.refresh_from_db()
    page.refresh_from_db()
    assert planned.status == "failed" and page.status == "draft"
    with pytest.raises(Http404):
        media.public_asset(ref)


def test_a_retirement_can_be_scheduled_whatever_the_photos_are(admin):
    page = _page(admin)
    pages.save_draft(page, _image(_photo(admin)), admin)
    assert schedule.schedule(page, "retire", timezone.now() + datetime.timedelta(1), admin)


def test_criterion_1_it_says_where_it_is_used_and_retiring_it_warns(admin, client):
    photo = _photo(admin, **COMPLETE)
    everywhere(photo, admin)
    library.save_pattern("Patró inventat", _image(photo), admin)
    draft = _page(admin, "esborrany")
    pages.save_draft(draft, _image(photo), admin)
    uses = {(use.label, use.public) for use in uses_of(photo, admin)}
    assert uses == {
        ("Pàgina «Proves»", True), ("Pàgina «Proves»", False), ("Notícia «Notícia»", True),
        ("Tutorial «Pas a pas»", True), ("Bloc compartit «Compartit»", False),
        ("Patró «Patró inventat»", False),
    }  # fmt: skip
    address = url("library_retire", photo.key)
    response = client.post(address, {"reason": "Ho demana l'autora"})
    assert response.status_code == 400 and "Pàgina «Proves»" in response.content.decode()
    assert MediaAsset.objects.get().status == "active"
    client.post(address, {"reason": "Ho demana l'autora", "confirmed": "on"})
    assert MediaAsset.objects.get().status == "retired"
    assert names(client.get(LIST)) == []


def test_an_unused_photo_is_retired_with_only_the_reason(admin, client):
    photo = _photo(admin, **COMPLETE)
    assert client.post(url("library_retire", photo.key), {"reason": " "}).status_code == 400
    assert client.post(url("library_retire", photo.key), {"reason": "Prova"}).status_code == 302


def test_who_only_picks_retires_nothing(make_admin, admin):  # noqa: F811
    photo = _photo(admin, **COMPLETE)
    client = admin_client(only(make_admin, "website.pages", "website.news", "activities.manage"))
    data = {"reason": "Prova", "confirmed": "on"}
    assert client.post(url("library_retire", photo.key), data).status_code == 404
    assert MediaAsset.objects.get().status == "active"


def test_the_name_of_a_draft_is_only_for_who_can_open_it(make_admin, admin):  # noqa: F811
    photo = _photo(admin, **COMPLETE)
    pages.save_draft(_page(admin), _image(photo), admin)
    news.save_news(None, actor=admin, title="Secreta", slug="s", body="T", image=photo,
                   date=datetime.date(2026, 5, 1))  # fmt: skip
    uses = uses_of(photo, only(make_admin, "website.media"))
    assert [(use.label, use.url) for use in uses] == [("Pàgina", ""), ("Notícia", "")]


def test_a_retired_news_item_is_no_longer_a_use(admin):
    photo = _photo(admin, **COMPLETE)
    NewsItem.objects.create(title="Vella", slug="v", body="T", date=datetime.date(2026, 5, 1),
                            image=photo, status="retired")  # fmt: skip
    assert uses_of(photo, admin) == []
