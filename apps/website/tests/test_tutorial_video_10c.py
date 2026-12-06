"""El vídeo dels tutorials amb servidor propi (T-M07-10c; RN-M07-26, RN-M07-05; P-687): un MP4 de
la biblioteca, o pujat des de la fitxa amb `media.upload_video` (darrere de
`website.video_upload_enabled`, apagat, i amb WP3). A l'ajuda, només si es pot publicar i amb les
fotos públiques enceses. Només dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import help as faq
from apps.website import media
from apps.website.models import MediaAsset, Tutorial
from apps.website.tests.test_media_07 import COMPLETE, _photo
from apps.website.tests.test_video_23 import _mp4

pytestmark = pytest.mark.django_db
R = Role.Code
STEPS = "Obre «Les meves quotes».\n\nPrem «Paga»."


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


def on(key):
    Setting.objects.filter(key=key).update(initial_value=True)


def a_video(admin, **details):
    on(media.VIDEO_UPLOADS)
    return media.upload_video(_mp4(), actor=admin, alt_text="Vídeo", shows_people=False, **details)


def test_a_published_tutorial_shows_a_publishable_video_from_our_server(client, admin):
    video = a_video(admin, **COMPLETE)
    tutorial = faq.save_tutorial(None, actor=admin, title="Com pagar", slug="pagar", steps=STEPS,
                                 video=video, published=True)  # fmt: skip
    url = reverse("website:tutorial", args=[tutorial.slug])
    assert "<video" not in client.get(url).content.decode()  # fotos públiques apagades (D2)
    on("website.public_images_enabled")
    media_url = reverse("website:media", args=[video.key])
    assert f'src="{media_url}"' in client.get(url).content.decode()
    response = client.get(media_url)
    assert response.status_code == 200 and response["Content-Type"] == media.MP4


def test_rn_m07_05_an_incomplete_video_or_a_photo_as_video_cannot_be_published(admin):
    incomplete = a_video(admin)  # sense autor ni permís
    with pytest.raises(ValidationError):
        faq.save_tutorial(None, actor=admin, title="A", slug="a", steps=STEPS, video=incomplete,
                          published=True)  # fmt: skip
    photo = _photo(admin, **COMPLETE)
    with pytest.raises(ValidationError):
        faq.save_tutorial(None, actor=admin, title="B", slug="b", steps=STEPS, video=photo)
    with pytest.raises(ValidationError):
        faq.save_tutorial(None, actor=admin, title="C", slug="c", steps=STEPS, image=incomplete)
    assert not Tutorial.objects.exists()


def test_the_form_uploads_a_video_only_with_the_switch_and_wp3(admin, make_admin):  # noqa: F811
    add = reverse("administration:website_tutorial_add")
    client = admin_client(admin)
    assert 'name="video_file"' not in client.get(add).content.decode()  # P-687: apagat
    on(media.VIDEO_UPLOADS)
    assert 'name="video_file"' in client.get(add).content.decode()
    board = admin_client(make_admin(R.BOARD))  # WP4 sense WP3
    assert 'name="video_file"' not in board.get(add).content.decode()
    data = {"title": "Com pagar", "slug": "pagar", "steps": STEPS, "order": 0}
    no_author = client.post(add, {**data, "video_file": _mp4()})
    assert no_author.status_code == 200 and not MediaAsset.objects.exists()
    response = client.post(add, {**data, "video_file": _mp4(), "video_author": "Autora Inventada",
                                 "video_licence": "Cedit al club"})  # fmt: skip
    assert response.status_code == 302
    tutorial = Tutorial.objects.get()
    assert tutorial.video.content_type == media.MP4 and tutorial.video.publishable
