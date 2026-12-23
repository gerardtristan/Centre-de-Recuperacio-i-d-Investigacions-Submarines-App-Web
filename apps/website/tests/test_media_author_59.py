"""T-M02-59 (P-849, decisió 111, provisional): l'autor d'una foto de la web es pot lligar a una
persona de la plataforma (`media.upload` i `media.update_details`, sense pantalla: P-843). En
esborrar-ne les dades, el crèdit de la web passa a «Foto: <website.unknown_author>», també a la
galeria, el lligam es treu i el nom que hi havia al registre passa a la referència. Només dades
inventades."""

import pytest

from apps.activities.tests.helpers import a_person
from apps.activities.tests.test_environment import manager  # noqa: F401 (fixture)
from apps.activities.tests.test_environment_photos import upload as upload_activity_photo
from apps.activities.tests.test_public_past import done  # noqa: F401 (fixture)
from apps.core import privacy
from apps.core.models import AuditEntry
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import media, pages, render
from apps.website import privacy as website_privacy
from apps.website.tests.test_blocks_106 import block
from apps.website.tests.test_credits_40 import admin, images_on  # noqa: F401 (fixture)
from apps.website.tests.test_media_07 import _photo
from apps.website.tests.test_photo_picker_30 import ref

pytestmark = pytest.mark.django_db
NAME = "Nomdautora Inventada"
PERMISSION = {"licence_note": "Cedida al club"}


def test_the_link_and_the_name_at_upload(admin):  # noqa: F811
    person = a_person(NAME)
    asset = _photo(admin, author_person=person, **PERMISSION)
    assert asset.author_person == person and asset.author == f"{NAME} Prova"
    written = _photo(admin, author="Signatura", author_person=person, **PERMISSION)
    assert written.author == "Signatura"
    outside = _photo(admin, author="Fotògraf de Fora", **PERMISSION)
    assert outside.author_person is None


def test_update_details_links_and_records_the_id(admin):  # noqa: F811
    person = a_person(NAME)
    asset = _photo(admin, author="Fotògraf de Fora", **PERMISSION)
    media.update_details(asset, actor=admin, author_person=person)
    asset.refresh_from_db()
    assert asset.author_person == person
    entry = AuditEntry.objects.get(action=media.ACTION_CHANGED, field="author_person")
    assert (entry.old_value, entry.new_value) == (None, person.pk)


def test_erasure_changes_the_credit_also_in_the_gallery(admin, images_on, manager, done):  # noqa: F811
    from apps.activities import environment_photos
    from apps.activities.models import Activity
    from apps.core.models import Setting

    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=True)
    Activity.objects.filter(pk=done.pk).update(status=Activity.Status.DONE)
    person = a_person(NAME)
    asset = _photo(admin, author_person=person, **PERMISSION)
    media.update_details(asset, actor=admin, author=f"{NAME} (signatura)")  # el nom, al registre
    shot = upload_activity_photo(done, manager, author="", author_person=person)
    environment_photos.mark_publishable(shot, by=manager)
    outside = _photo(admin, author="Fotògraf de Fora", **PERMISSION)
    page = pages.save_page(None, actor=admin, slug="proves-autor-rgpd", title="Galeria")[0]
    gallery = [block("gallery", media=[str(asset.key), ref(shot), str(outside.key)], caption="")]
    assert NAME in render.render_blocks(gallery, page)

    privacy.anonymise_person(person, by=admin)

    asset.refresh_from_db()
    assert (asset.author, asset.author_person) == ("C.R.I.S.", None)
    html = render.render_blocks(gallery, page)
    assert "<figcaption>Fotos: C.R.I.S. i Fotògraf de Fora</figcaption>" in html
    assert NAME not in html
    single = render.render_blocks([block("image", media=str(asset.key), caption="")], page)
    assert "<figcaption>Foto: C.R.I.S.</figcaption>" in single
    # El nom que hi havia al registre ja no hi és: passa a la referència.
    person.refresh_from_db()
    changed = AuditEntry.objects.get(action=media.ACTION_CHANGED, field="author")
    assert changed.old_value == changed.new_value == person.anonymous_ref
    erased = AuditEntry.objects.get(action=website_privacy.PHOTO_AUTHOR_ANONYMISED)
    assert erased.details == {"ref": person.anonymous_ref} and NAME not in repr(vars(erased))
    assert privacy.export_person(person)["web"]["fotos_de_que_es_autora"] == []


def test_the_export_has_the_photos_without_the_file(admin, images_on):  # noqa: F811
    person = a_person(NAME)
    asset = _photo(admin, author_person=person, **PERMISSION)
    _photo(admin, author_person=a_person("Una Altra"), **PERMISSION)
    rows = privacy.export_person(person)["web"]["fotos_de_que_es_autora"]
    assert rows == [{"foto": "Una barca", "pujada_el": asset.uploaded_at, "publicada": False}]
    page = pages.save_page(None, actor=admin, slug="proves-autor-export", title="Foto")[0]
    pages.publish_page(page, [{"kind": "image", "media": str(asset.key)}], admin)
    assert privacy.export_person(person)["web"]["fotos_de_que_es_autora"][0]["publicada"] is True


# --- Revisió (P-849) ----------------------------------------------------------------------------


def test_review_the_erasure_summary_counts_the_photos(admin):  # noqa: F811
    person = a_person(NAME)
    _photo(admin, author_person=person, **PERMISSION)
    lines = privacy._MODULES["web"].describe(person)
    assert "És autora d'1 foto de la web: el crèdit passarà a «Foto: C.R.I.S.»." in lines
    assert NAME not in " ".join(lines)


def test_review_the_erasure_also_blanks_an_own_credit(admin, images_on):  # noqa: F811
    person = a_person(NAME)
    asset = _photo(
        admin, author_person=person, credit=f"Foto: {NAME}", licence_note=f"Cedida per {NAME}",
    )  # fmt: skip
    page = pages.save_page(None, actor=admin, slug="proves-credit-propi-rgpd", title="Foto")[0]
    image = [block("image", media=str(asset.key), caption="")]
    assert f"Foto: {NAME}" in render.render_blocks(image, page)

    privacy.anonymise_person(person, by=admin)

    asset.refresh_from_db()
    html = render.render_blocks(image, page)
    assert NAME not in html and "<figcaption>Foto: C.R.I.S.</figcaption>" in html
    assert asset.credit == "" and NAME not in asset.licence_note
    assert asset.publishable  # el permís de l'autor no es perd: el crèdit passa a «C.R.I.S.»


def test_enc063_the_erasure_blanks_the_reason_of_a_retired_photo(admin):  # noqa: F811
    person = a_person(NAME)
    asset = _photo(admin, author_person=person, **PERMISSION)
    media.retire(asset, actor=admin, reason=f"Ho demana {NAME}")

    privacy.anonymise_person(person, by=admin)

    asset.refresh_from_db()
    assert (asset.status, asset.retired_reason) == ("retired", "Esborrat RGPD de la persona.")
    assert not AuditEntry.objects.filter(reason__contains=NAME).exists()


def test_review_an_anonymised_person_cannot_be_the_author(admin):  # noqa: F811
    from django.core.exceptions import ValidationError

    person = privacy.anonymise_person(a_person(NAME), by=admin)
    with pytest.raises(ValidationError):
        _photo(admin, author_person=person, **PERMISSION)
    asset = _photo(admin, **PERMISSION)
    with pytest.raises(ValidationError):
        media.update_details(asset, actor=admin, author_person=person)


def test_review_a_technical_person_cannot_be_the_author(admin):  # noqa: F811
    """Revisió de la T-M02-61: el servei refusa qui refusa el selector, no només el formulari."""
    from django.core.exceptions import ValidationError

    person = a_person(NAME)
    person.origin = person.Origin.TECHNICAL
    person.save()
    with pytest.raises(ValidationError):
        _photo(admin, author_person=person, **PERMISSION)
    asset = _photo(admin, **PERMISSION)
    with pytest.raises(ValidationError):
        media.update_details(asset, actor=admin, author_person=person)
