"""Selector de fotos amb dues pestanyes (T-M07-30, decisió 106; RN-M07-22, CA-M07-31):
«Biblioteca de la web» i «Fotos d'activitats», on només hi ha les que el 02 dona com a
publicables amb consentiment. Un bloc en desa la referència (`activitat-<n>`), que es torna a
comprovar en publicar. Només dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.activities import environment, environment_photos
from apps.activities.models import Activity
from apps.activities.tests.test_environment import env_outing, manager  # noqa: F401 (fixture)
from apps.activities.tests.test_environment_photos import upload
from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import blocks, media, pages, review
from apps.website.editor_forms import BlockForm
from apps.website.tests.test_blocks_106 import block
from apps.website.tests.test_media_07 import COMPLETE, _photo

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


@pytest.fixture
def photos(manager):  # noqa: F811
    """Una sortida feta i publicada amb una foto publicable, una amb persones i consentiment, una
    sense marcar i una amb persones sense consentiment (P-41 encès només aquí)."""
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=True)
    done = env_outing(manager)
    Activity.objects.filter(pk=done.pk).update(published_at=timezone.now())
    done.refresh_from_db()
    environment.record_results(done, by=manager, waste_grams=1000)
    ok = environment_photos.mark_publishable(upload(done, manager), by=manager)
    consent = environment_photos.mark_publishable(
        upload(done, manager, shows_people=True, people_consent=True), by=manager
    )
    unmarked = upload(done, manager)
    no_consent = upload(done, manager, shows_people=True)
    return {"ok": ok, "consent": consent, "unmarked": unmarked, "no_consent": no_consent}


def ref(photo) -> str:
    return f"activitat-{photo.pk}"


@pytest.mark.parametrize("value", ["activitat-1", "activitat-123456789012345678"])
def test_a_photo_field_takes_an_activity_photo_reference(value):
    blocks.validate([block("image", media=value)], publishing=True)


@pytest.mark.parametrize(
    "value", ["activitat-0", "activitat-01", "activitat-x", "activitat-", "Activitat-1",
              "activitat-1234567890123456789", "activitat-1 "],
)  # fmt: skip
def test_a_malformed_activity_reference_is_rejected(value):
    with pytest.raises(ValidationError):
        blocks.validate([block("image", media=value)], publishing=False)


def test_a_file_field_never_takes_an_activity_photo():
    with pytest.raises(ValidationError):
        blocks.validate([block("file", file="activitat-1")], publishing=False)


def test_ca_m07_31_the_activity_tab_has_only_publishable_photos_with_consent(admin, photos):
    asset = _photo(admin, **COMPLETE)
    _photo(admin)  # sense autor ni permís: no es pot publicar
    library, done = BlockForm("image").fields["media"].photo_tabs
    assert library["photos"] == [(str(asset.key), asset.alt_text)]
    assert {value for value, _name in done["photos"]} == {ref(photos["ok"]), ref(photos["consent"])}
    assert all("Autora Inventada" not in name for _value, name in done["photos"])


def test_with_p41_off_the_activity_tab_is_empty(photos):
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=False)
    assert BlockForm("gallery").fields["media"].photo_tabs[1]["photos"] == []


def test_the_form_saves_the_reference_and_refuses_a_photo_that_is_not_offered(photos):
    form = BlockForm("image", {"media": ref(photos["ok"]), "width": "normal"})
    assert form.is_valid() and form.to_block({"kind": "image"})["media"] == ref(photos["ok"])
    for photo in (photos["unmarked"], photos["no_consent"]):
        assert not BlockForm("image", {"media": ref(photo), "width": "normal"}).is_valid()
    gallery = {"media": [ref(photos["ok"]), ref(photos["consent"])], "columns": "2"}
    assert BlockForm("gallery", gallery).is_valid()


def test_publishing_checks_the_activity_photo_again(admin, manager, photos):  # noqa: F811
    media.check_publishable([ref(photos["ok"])])
    environment_photos.retire(photos["ok"], by=manager, reason="Motiu inventat")
    with pytest.raises(ValidationError):
        media.check_publishable([ref(photos["ok"])])
    page = pages.save_page(None, actor=admin, slug="fotos-inventada", title="Fotos")[0]
    with pytest.raises(ValidationError):
        pages.publish_page(page, [block("image", media=ref(photos["ok"]))], admin)
    Setting.objects.filter(key="website.public_images_enabled").update(initial_value=True)
    assert review.review(page, [block("image", media=ref(photos["ok"]))]) == [
        "Alguna foto d'activitat ja no es pot publicar."
    ]


def test_the_editor_shows_the_two_tabs_and_opens_the_chosen_photo(admin, photos):
    page = pages.save_page(None, actor=admin, slug="selector-inventat", title="Selector")[0]
    pages.save_draft(page, [block("image", media=ref(photos["ok"]))], admin)
    url = reverse("administration:website_page_editor", args=[page.pk])
    html = admin_client(admin).get(f"{url}?bloc=0").content.decode()
    assert 'role="tab"' in html and "Biblioteca de la web" in html
    assert "Fotos d&#x27;activitats" in html
    assert f'value="{ref(photos["ok"])}" checked' in html
    assert ref(photos["unmarked"]) not in html and ref(photos["no_consent"]) not in html
