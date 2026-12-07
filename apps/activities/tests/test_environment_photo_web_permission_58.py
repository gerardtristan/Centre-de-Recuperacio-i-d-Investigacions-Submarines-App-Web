"""T-M02-58 (P-845, decisió 111, provisional): el permís de l'autor diu que la foto es pot publicar
a la web del club amb el seu nom de crèdit. Les fotos pujades amb el text antic no es publiquen
fins que AC14 registra que l'autor ho ha tornat a autoritzar. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.activities import environment_photos, public
from apps.activities.models import EnvironmentalPhoto
from apps.core.models import AuditEntry
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .test_environment import manager  # noqa: F401 (fixture)
from .test_environment_photo_views import page
from .test_environment_photos import upload
from .test_public_past import LATER, done, switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
ACTION = ">L'autor ha autoritzat el text nou</button>"


def old_photo(done, manager):  # noqa: F811
    """Una foto marcada publicable però pujada amb el text antic («ús intern»)."""
    photo = environment_photos.mark_publishable(upload(done, manager), by=manager)
    EnvironmentalPhoto.objects.filter(pk=photo.pk).update(web_permission_at=None)
    photo.refresh_from_db()
    return photo


def reauthorise_url(photo):
    return reverse(
        "administration:activity_environment_photo_reauthorise",
        args=[photo.result.activity_id, photo.pk],
    )


def test_a_new_photo_gets_the_web_permission(done, manager, switch_on):  # noqa: F811
    assert upload(done, manager).web_permission_at is not None


def test_an_old_photo_is_not_published_even_if_marked(done, manager, switch_on):  # noqa: F811
    photo = old_photo(done, manager)
    assert photo.publishable
    assert public.publishable_photos(done.pk, today=LATER) == []
    assert public.publishable_photo(photo.pk, today=LATER) is None
    assert public.public_past_list(today=LATER)[0].photo is None


def test_reauthorised_it_is_published_with_the_permission_recorded(done, manager, switch_on):  # noqa: F811
    photo = old_photo(done, manager)
    client = admin_client(manager)
    assert client.post(reauthorise_url(photo), {"confirm": "on"}).status_code == 303
    photo.refresh_from_db()
    assert photo.web_permission_at is not None
    assert [p.pk for p in public.publishable_photos(done.pk, today=LATER)] == [photo.pk]
    entry = AuditEntry.objects.get(action=environment_photos.REAUTHORISED)
    assert (entry.target_id, entry.field, entry.old_value) == (
        str(photo.pk),
        "web_permission_at",
        None,
    )
    assert entry.actor_account_id == manager.pk
    # Una segona vegada no canvia la data ni deixa cap altra entrada.
    before = photo.web_permission_at
    client.post(reauthorise_url(photo), {"confirm": "on"})
    photo.refresh_from_db()
    assert photo.web_permission_at == before
    assert AuditEntry.objects.filter(action=environment_photos.REAUTHORISED).count() == 1


def test_without_the_confirmation_nothing_changes(done, manager, switch_on):  # noqa: F811
    photo = old_photo(done, manager)
    admin_client(manager).post(reauthorise_url(photo), {})
    photo.refresh_from_db()
    assert photo.web_permission_at is None
    assert not AuditEntry.objects.filter(action=environment_photos.REAUTHORISED).exists()


def test_the_board_has_no_action_and_the_server_refuses_it(done, manager, switch_on, make_admin):  # noqa: F811
    photo = old_photo(done, manager)
    board = admin_client(make_admin("board"))
    html = board.get(page(done)).content.decode()
    assert "Cal tornar-ho a autoritzar" in html and ACTION not in html
    assert board.post(reauthorise_url(photo), {"confirm": "on"}).status_code == 404
    photo.refresh_from_db()
    assert photo.web_permission_at is None
    html = admin_client(manager).get(page(done)).content.decode()
    assert ACTION in html


def test_a_retired_photo_is_not_reauthorised(done, manager, switch_on):  # noqa: F811
    photo = old_photo(done, manager)
    environment_photos.retire(photo, by=manager, reason="Motiu inventat")
    admin_client(manager).post(reauthorise_url(photo), {"confirm": "on"})
    photo.refresh_from_db()
    assert photo.web_permission_at is None


def test_the_new_texts(done, manager, switch_on):  # noqa: F811
    html = admin_client(manager).get(page(done)).content.decode()
    assert "Ús intern" not in html and "internament" not in html
    assert (
        "L&#x27;autor ha donat permís perquè la foto es publiqui a la web del club amb el seu nom "
        "com a crèdit. Si no vol que hi surti el nom, sortirà «Foto: C.R.I.S.»."
    ) in html
    assert "es pot publicar a la web del club amb el seu nom com a crèdit" in html
