"""Revisió independent del lot 3 (30/11/2026): una publicació programada no publica un esborrany
canviat després de programar-la (T-M07-22), canviar un bloc compartit treu la marca de revisió
(T-M07-26) i un vídeo pujat amb un tutorial que no es desa no deixa el fitxer (T-M07-10c). Només
dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import help as faq
from apps.website import library, media, pages, schedule
from apps.website.models import PageVersion, ScheduledAction, SharedBlock
from apps.website.tests.test_versions_22 import H1, H2, admin, page  # noqa: F401 (fixtures)
from apps.website.tests.test_video_23 import _mp4

pytestmark = pytest.mark.django_db
S = ScheduledAction.Status


def test_a_scheduled_publication_does_not_publish_a_draft_changed_afterwards(page, admin):  # noqa: F811
    pages.save_draft(page, [H1], admin)
    run_at = timezone.now() + datetime.timedelta(minutes=5)
    item = schedule.schedule(page, ScheduledAction.Action.PUBLISH, run_at, admin)
    pages.save_draft(page, [H1, H2], admin)  # un canvi que cap WP1b no ha vist
    schedule.run_due(now=run_at + datetime.timedelta(minutes=1))
    item.refresh_from_db()
    assert item.status == S.FAILED and item.error
    assert not PageVersion.objects.filter(page=page).exists()


def test_a_scheduled_publication_of_the_unchanged_draft_still_runs(page, admin):  # noqa: F811
    pages.save_draft(page, [H1], admin)
    run_at = timezone.now() + datetime.timedelta(minutes=5)
    item = schedule.schedule(page, ScheduledAction.Action.PUBLISH, run_at, admin)
    schedule.run_due(now=run_at + datetime.timedelta(minutes=1))
    item.refresh_from_db()
    assert item.status == S.DONE and PageVersion.objects.get(page=page).blocks[0]["text"] == "Un"


def test_changing_a_shared_block_takes_its_pages_out_of_review(page, admin):  # noqa: F811
    Setting.objects.filter(key=pages.REVIEW_FLOW).update(initial_value=True)
    library.save_shared("Títol comú", H1, admin)
    shared = SharedBlock.objects.get()
    pages.save_draft(page, [{"kind": "shared", "shared": shared.pk, "hidden": False}], admin)
    pages.request_review(page, admin)
    assert pages.in_review(page)
    library.save_shared(shared, H2, admin)  # contingut que ningú no ha revisat
    assert not pages.in_review(page)
    with pytest.raises(ValidationError):
        pages.publish_draft(page, admin)


def test_a_video_uploaded_with_a_tutorial_that_is_not_saved_leaves_no_file(
    admin,  # noqa: F811
    monkeypatch,
):
    Setting.objects.filter(key=media.VIDEO_UPLOADS).update(initial_value=True)
    uploaded = []
    real_upload = media.upload_video

    def spy(*args, **kwargs):
        uploaded.append(real_upload(*args, **kwargs))
        return uploaded[-1]

    def fail(*args, **kwargs):
        raise ValidationError("Error inventat en desar")

    monkeypatch.setattr(media, "upload_video", spy)
    monkeypatch.setattr(faq, "save_tutorial", fail)
    data = {"title": "Com pagar", "slug": "pagar", "steps": "Pas u.", "order": 0,
            "video_file": _mp4(), "video_author": "Autora Inventada",
            "video_licence": "Cedit al club"}  # fmt: skip
    response = admin_client(admin).post(reverse("administration:website_tutorial_add"), data)
    assert response.status_code == 200 and uploaded
    assert not storages["private"].exists(uploaded[0].storage_key)
