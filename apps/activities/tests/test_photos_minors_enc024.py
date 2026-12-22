"""ENC-024 (P-1050 B, decisió 128; protocol de menors §5): una foto on surten menors d'edat només
es publica si diu quines persones hi surten i totes tenen el consentiment d'imatges registrat; si
una el retira o se n'esborren les dades, la foto es retira. Només dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.activities import privacy as activities_privacy
from apps.activities import public
from apps.activities.models import EnvironmentalPhoto
from apps.core import consents, privacy
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website.models import MediaAsset

from .helpers import a_person
from .test_environment import manager  # noqa: F401 (fixture)
from .test_environment_photo_views import page, post_photo
from .test_environment_photos import environment_photos, upload
from .test_public_past import LATER, done, switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db


@pytest.fixture
def images(make_admin):  # noqa: F811
    text = "Text de prova: ús d'imatges."
    return consents.publish_text("images", text, by=make_admin(Role.Code.ADMINISTRATOR))


@pytest.fixture
def photo(done, manager, switch_on):  # noqa: F811
    return upload(done, manager, shows_minors=True, shows_people=True, people_consent=True)


def a_minor(name="Menor"):
    return a_person(name)


def consenting(images, name="Menor"):
    person = a_minor(name)
    consents.grant(person, "images", channel="web")
    return person


def add(photo, person, by):
    return environment_photos.change_person(photo, person.pk, add=True, by=by)


def shown(photo):
    return [p.pk for p in public.publishable_photos(photo.result.activity_id, today=LATER)]


def test_p_1050_the_checkbox_of_who_uploads_does_not_count(photo, manager):  # noqa: F811
    assert photo.shows_minors and photo.shows_people and not photo.people_consent
    with pytest.raises(ValidationError, match="menors d'edat"):
        environment_photos.mark_publishable(photo, by=manager)
    # Encara que la fila digui que és publicable, el servei públic la torna a comprovar.
    EnvironmentalPhoto.objects.update(publishable=True, people_consent=True)
    assert shown(photo) == []


def test_p_1050_every_named_person_needs_the_recorded_consent(photo, manager, images):  # noqa: F811
    add(photo, consenting(images, "Una"), manager)
    other = a_minor("Altra")
    add(photo, other, manager)
    with pytest.raises(ValidationError):
        environment_photos.mark_publishable(photo, by=manager)
    consents.grant(other, "images", channel="web")
    environment_photos.mark_publishable(photo, by=manager)
    assert shown(photo) == [photo.pk]


def test_p_1050_an_older_photo_is_not_published_by_itself(done, manager, switch_on):  # noqa: F811
    """Les fotos amb persones pujades abans no diuen si hi surten menors (les migracions 0038)."""
    old = upload(done, manager, shows_people=True, people_consent=True)
    environment_photos.mark_publishable(old, by=manager)
    assert shown(old) == [old.pk]
    old.result.photos.update(shows_minors=None)
    assert shown(old) == []
    old.refresh_from_db()
    with pytest.raises(ValidationError):
        environment_photos.mark_publishable(old, by=manager)
    asset = MediaAsset(
        alt_text="Una sortida", author="Autora Inventada", licence_note="Cedida al club",
        shows_people=True, people_consent=True, shows_minors=None,
    )  # fmt: skip
    assert not asset.publishable


def test_p_1050_minors_imply_people_even_if_not_ticked(done, manager, switch_on):  # noqa: F811
    assert upload(done, manager, shows_minors=True).shows_people


def test_p_1050_withdrawing_one_consent_retires_the_photo(photo, manager, images):  # noqa: F811
    person = consenting(images)
    add(photo, person, manager)
    add(photo, consenting(images, "Altra"), manager)
    environment_photos.mark_publishable(photo, by=manager)
    consents.withdraw(person, "images", channel="web")
    photo.refresh_from_db()
    assert (photo.status, photo.publishable, shown(photo)) == ("retired", False, [])
    entry = AuditEntry.objects.get(action=environment_photos.RETIRED)
    assert entry.actor_kind == AuditEntry.ActorKind.SYSTEM and "Menor" not in entry.reason


def test_other_consents_and_other_people_do_not_retire_it(photo, manager, images, make_admin):  # noqa: F811
    person = consenting(images)
    add(photo, person, manager)
    consents.withdraw(consenting(images, "Fora"), "images", channel="web")
    consents.publish_text("newsletter", "Text de prova.", by=make_admin(Role.Code.ADMINISTRATOR))
    consents.grant(person, "newsletter", channel="web")
    consents.withdraw(person, "newsletter", channel="web")
    photo.refresh_from_db()
    assert photo.status == "active"


def test_changing_who_appears_takes_the_mark_away(photo, manager, images):  # noqa: F811
    one, two = consenting(images, "Una"), consenting(images, "Dues")
    add(photo, one, manager)
    add(photo, two, manager)
    environment_photos.mark_publishable(photo, by=manager)
    environment_photos.change_person(photo, two.pk, add=False, by=manager)
    photo.refresh_from_db()
    assert not photo.publishable and list(photo.people.all()) == [one]
    entries = AuditEntry.objects.filter(action=environment_photos.PEOPLE_CHANGED)
    assert [(e.old_value, e.new_value) for e in entries.order_by("pk")][-1] == (two.pk, None)
    assert "Dues" not in repr([vars(e) for e in entries])


def test_only_ac14_with_edit_names_people(photo, manager, images, make_admin):  # noqa: F811
    person = consenting(images, "Nomvisible")
    board = make_admin("board")
    with pytest.raises(Http404):
        add(photo, person, board)
    activity = photo.result.activity
    url = reverse("administration:activity_environment_photo_people", args=[activity.pk, photo.pk])
    assert admin_client(board).post(url, {"person": person.pk}).status_code == 404
    client = admin_client(manager)
    assert client.get(url).status_code == 405
    assert client.post(url, {"person": person.pk}).status_code == 303
    assert "Nomvisible" in client.get(page(activity)).content.decode()
    seen = admin_client(board).get(page(activity)).content.decode()
    assert "Menors, amb tots els consentiments" in seen and "Nomvisible" not in seen
    client.post(url, {"remove": person.pk})
    client.post(url, {"person": "abc"})  # un id que no val: cap canvi i cap error 500
    assert not photo.people.exists()
    assert (
        "Menors, falten consentiments" in admin_client(board).get(page(activity)).content.decode()
    )


def test_the_form_saves_the_mark_and_the_switch_closes_the_route(photo, manager):  # noqa: F811
    activity = photo.result.activity
    client = admin_client(manager)
    post_photo(client, activity, shows_minors="on")
    assert EnvironmentalPhoto.objects.filter(shows_minors=True, shows_people=True).count() == 2
    environment_photos.EnvironmentalPhoto.objects.filter(pk=photo.pk).update(shows_minors=False)
    with pytest.raises(ValidationError):  # sense menors, no es demanen noms (mínim de dades)
        add(photo, a_minor(), manager)


def test_the_export_and_the_erasure_reach_the_photos(photo, manager, images, make_admin):  # noqa: F811
    person = consenting(images, "Nomesborrat")
    add(photo, person, manager)
    environment_photos.mark_publishable(photo, by=manager)
    (row,) = privacy.export_person(person)["activitats"]["fotos_on_surt"]
    assert row["activitat"] == photo.result.activity.title and row["estat"] == "Activa"
    assert any("1 foto" in line for line in activities_privacy.describe(person))

    privacy.anonymise_person(person, by=make_admin(Role.Code.ADMINISTRATOR))

    photo.refresh_from_db()
    assert photo.status == "retired" and not photo.people.exists() and shown(photo) == []
    entry = AuditEntry.objects.get(action=activities_privacy.PHOTO_PERSON_REMOVED)
    person.refresh_from_db()
    assert entry.details["ref"] == person.anonymous_ref
    assert privacy.export_person(person)["activitats"]["fotos_on_surt"] == []


def test_a_photo_of_the_web_library_with_minors_is_never_publishable():
    """La biblioteca de la web no diu quines persones hi surten."""
    asset = MediaAsset(
        alt_text="Una sortida", author="Autora Inventada", licence_note="Cedida al club",
        shows_people=True, people_consent=True,
    )  # fmt: skip
    assert asset.publishable
    asset.shows_minors = True
    assert not asset.publishable
