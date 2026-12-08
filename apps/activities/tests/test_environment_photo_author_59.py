"""T-M02-59 (P-849, decisió 111, provisional): l'autor d'una foto de la sortida es pot lligar a una
persona de la plataforma (la drecera «Soc jo» del selector, P-880 B). En esborrar-ne les dades,
el crèdit passa a l'ajust `website.unknown_author` i el lligam es treu; a l'exportació hi surten
les seves fotos, sense el fitxer. Un autor de fora queda com a text lliure. Dades inventades."""

import pytest
from django.urls import reverse

from apps.activities import privacy as activities_privacy
from apps.activities import public
from apps.activities.models import Activity, EnvironmentalPhoto
from apps.core import privacy
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .helpers import a_person
from .test_environment import manager  # noqa: F401 (fixture)
from .test_environment_photo_views import post_photo
from .test_environment_photos import environment_photos, upload
from .test_public_past import LATER, done, switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
NAME = "Nomdautora Inventada"


def linked(done, manager, person, **extra):  # noqa: F811
    photo = upload(done, manager, author="", author_person=person, **extra)
    return environment_photos.mark_publishable(photo, by=manager)


def test_i_am_the_author_links_the_uploader_with_their_name(done, manager, switch_on):  # noqa: F811
    client = admin_client(manager)
    post_photo(client, done, author="", author_person=str(manager.person.pk))
    photo = EnvironmentalPhoto.objects.get()
    assert photo.author_person == manager.person and photo.author == str(manager.person)


def test_a_written_author_wins_over_the_name(done, manager, switch_on):  # noqa: F811
    post_photo(admin_client(manager), done, author="Foto Signada", author_person=manager.person.pk)
    photo = EnvironmentalPhoto.objects.get()
    assert photo.author_person == manager.person and photo.author == "Foto Signada"


def test_an_outside_author_is_free_text(done, manager, switch_on, make_admin):  # noqa: F811
    post_photo(admin_client(manager), done, author="Fotògraf de Fora")
    photo = EnvironmentalPhoto.objects.get()
    assert (photo.author_person, photo.author) == (None, "Fotògraf de Fora")
    privacy.anonymise_person(a_person(NAME), by=make_admin(Role.Code.ADMINISTRATOR))
    photo.refresh_from_db()
    assert photo.author == "Fotògraf de Fora"


def test_the_export_has_the_photos_without_the_file(done, manager, switch_on):  # noqa: F811
    Activity.objects.filter(pk=done.pk).update(status=Activity.Status.DONE)
    person = a_person(NAME)
    shown = linked(done, manager, person)
    hidden = upload(done, manager, author="", author_person=person)  # no marcada publicable
    linked(done, manager, a_person("Una Altra"))  # d'una altra persona: no hi surt
    rows = privacy.export_person(person)["activitats"]["fotos_de_que_es_autora"]
    assert rows == [
        {"activitat": done.title, "pujada_el": shown.uploaded_at, "publicable_a_la_web": True},
        {"activitat": done.title, "pujada_el": hidden.uploaded_at, "publicable_a_la_web": False},
    ]


def test_erasure_changes_the_credit_and_removes_the_link(done, manager, switch_on, make_admin):  # noqa: F811
    person = a_person(NAME)
    photo = linked(done, manager, person)
    assert public.publishable_photos(done.pk, today=LATER)[0].author == str(person)

    privacy.anonymise_person(person, by=make_admin(Role.Code.ADMINISTRATOR))

    photo.refresh_from_db()
    assert (photo.author, photo.author_person) == ("C.R.I.S.", None)
    assert [p.author for p in public.publishable_photos(done.pk, today=LATER)] == ["C.R.I.S."]
    entry = AuditEntry.objects.get(action=activities_privacy.PHOTO_AUTHOR_ANONYMISED)
    assert entry.target_id == str(photo.pk) and NAME not in repr(vars(entry))
    # Ja no surt enlloc: ni a l'exportació ni a la pantalla de la sortida.
    assert privacy.export_person(person)["activitats"]["fotos_de_que_es_autora"] == []
    html = admin_client(manager).get(reverse("administration:activity_environment", args=[done.pk]))
    assert NAME not in html.content.decode()
