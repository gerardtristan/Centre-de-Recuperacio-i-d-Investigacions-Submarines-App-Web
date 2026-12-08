"""Revisió de la T-M02-58 i la T-M02-59 (P-845 i P-849, decisió 111, provisional): el resum de
l'esborrat RGPD diu quantes fotos porten el nom de la persona (i la purga de «Crea el compte» no
se les salta), l'esborrat neteja els motius del registre sobre aquestes fotos, una persona
anonimitzada no pot ser autora, només es lliga la persona enviada (P-880 B, decisió 112) i els
formularis de cada fila tenen identificadors propis. Només dades inventades."""

import re

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.urls import reverse

from apps.accounts import signup
from apps.accounts.models import Account
from apps.accounts.tests.test_signup_108 import URL, _data
from apps.accounts.tests.test_signup_108 import texts as texts  # noqa: F401 (fixture)
from apps.accounts.tests.test_signup_108c import _expire
from apps.activities import environment_photos
from apps.activities import privacy as activities_privacy
from apps.activities.models import EnvironmentalPhoto
from apps.core import privacy
from apps.core.models import AuditEntry, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .helpers import a_person
from .test_environment import manager  # noqa: F401 (fixture)
from .test_environment_photo_views import page, post_photo
from .test_environment_photos import upload
from .test_public_past import done, switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
NAME = "Nomdautora Inventada"


def test_the_erasure_summary_counts_the_photos(done, manager, switch_on):  # noqa: F811
    person = a_person(NAME)
    upload(done, manager, author="", author_person=person)
    upload(done, manager, author="", author_person=person)
    lines = privacy._MODULES["activitats"].describe(person)
    assert "És autora de 2 fotos de les sortides: el crèdit passarà a «Foto: C.R.I.S.»." in lines
    assert NAME not in " ".join(lines)


def test_the_signup_purge_does_not_skip_a_photo_author(texts, done, manager, switch_on):  # noqa: F811
    """La purga de «Crea el compte» no crida els mòduls: si la persona és autora d'una foto,
    no es pot anonimitzar deixant-hi el nom. Ara el resum ho diu i la purga se la salta."""
    Client().post(URL, _data())
    account = Account.objects.get(login="nura.blau@example.org")
    photo = upload(done, manager, author="", author_person=account.person)
    _expire(account)
    assert signup.purge_expired() == 0
    account.person.refresh_from_db()
    photo.refresh_from_db()
    assert account.person.status == Person.Status.ACTIVE
    assert photo.author_person == account.person and photo.author == str(account.person)


def test_the_erasure_cleans_the_log_reasons_about_the_photos(done, manager, switch_on, make_admin):  # noqa: F811
    person = a_person(NAME)
    photo = upload(done, manager, author="", author_person=person)
    environment_photos.retire(photo, by=manager, reason=f"La {NAME} ho ha demanat")

    person = privacy.anonymise_person(person, by=make_admin(Role.Code.ADMINISTRATOR))

    retired = AuditEntry.objects.get(action=environment_photos.RETIRED)
    assert retired.reason == person.anonymous_ref
    erased = AuditEntry.objects.get(action=activities_privacy.PHOTO_AUTHOR_ANONYMISED)
    assert erased.details == {"ref": person.anonymous_ref}


def test_an_anonymised_person_cannot_be_the_author(done, manager, switch_on, make_admin):  # noqa: F811
    person = privacy.anonymise_person(a_person(NAME), by=make_admin(Role.Code.ADMINISTRATOR))
    with pytest.raises(ValidationError):
        upload(done, manager, author="", author_person=person)
    assert not EnvironmentalPhoto.objects.exists()


def test_only_the_posted_person_is_linked(done, manager, switch_on):  # noqa: F811
    other = a_person(NAME)
    client = admin_client(manager)
    post_photo(client, done, author="", author_person=str(other.pk))
    post_photo(client, done, author="Algú de Fora")  # sense persona: qui la puja no s'hi lliga
    first, second = EnvironmentalPhoto.objects.order_by("pk")
    assert first.author_person == other
    assert second.author_person is None and second.author == "Algú de Fora"


def test_each_row_has_its_own_form_ids(done, manager, switch_on):  # noqa: F811
    for _ in range(2):
        photo = upload(done, manager)
    EnvironmentalPhoto.objects.update(web_permission_at=None)
    html = admin_client(manager).get(page(done)).content.decode()
    ids = re.findall(r' id="([^"]+)"', html)
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})
    assert f'for="reautoritza-{photo.pk}-confirm"' in html
    assert f'id="reautoritza-{photo.pk}-confirm"' in html


def test_the_reauthorise_form_with_a_prefix_still_works(done, manager, switch_on):  # noqa: F811
    photo = upload(done, manager)
    EnvironmentalPhoto.objects.filter(pk=photo.pk).update(web_permission_at=None)
    url = reverse("administration:activity_environment_photo_reauthorise", args=[done.pk, photo.pk])
    admin_client(manager).post(url, {"confirm": "on"})
    photo.refresh_from_db()
    assert photo.web_permission_at is not None
