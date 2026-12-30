# ruff: noqa: F811 (les proves reben les fixtures importades)
"""ENC-178 (a), decisió 134 (RN-M07-29, RN-M02-23 i 68): les fotos de cada activitat, a la
biblioteca, com una carpeta de només lectura. Només dades i imatges inventades."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.activities import comments, environment_photos, photo_folders
from apps.activities.tests.test_comentaris_enc146 import a_file
from apps.activities.tests.test_environment import env_outing, manager  # noqa: F401 (fixture)
from apps.activities.tests.test_environment_photos import upload
from apps.core.models import AuditEntry, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import pages
from apps.website.tests.test_biblioteca_fotos_enc178 import only, url
from apps.website.tests.test_media_07 import PNG, _page
from apps.website.tests.test_photo_picker_30 import admin, photos, ref  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
WP3, AC7, AC14 = "website.media", "activities.manage", "activities.environment.manage"


@pytest.fixture
def activity(photos, manager):
    """La sortida de `photos` (dues de publicables i dues d'internes), amb un comentari que porta
    una imatge i un document."""
    activity = photos["ok"].result.activity
    comments.publish(activity, by=manager, text="Plànol inventat.",
                     uploads=[a_file("planol.png", PNG), a_file()])  # fmt: skip
    return activity


def seen(account, activity):
    """El que hi veu el compte: referències, fitxers que pot obrir i imatges de comentaris."""
    client = admin_client(account)
    assert list(client.get(url("library_activities")).context["page"]) == [activity]
    rows = client.get(url("library_activity", activity.pk)).context["photos"]
    return (
        {photo.ref for photo, _text, _uses in rows if photo.ref},
        {photo.file for photo, _text, _uses in rows if photo.file and not photo.comment},
        [photo.name for photo, _text, _uses in rows if photo.comment],
    )


def test_each_account_sees_only_what_the_activity_lets_it_see(make_admin, photos, activity):
    public = {ref(photos["ok"]), ref(photos["consent"])}
    every_file = {photo.file_id for photo in photos.values()}
    assert seen(only(make_admin, WP3), activity) == (public, set(), [])
    assert seen(only(make_admin, AC7), activity) == (public, set(), ["planol.png"])
    assert seen(only(make_admin, WP3, AC14), activity) == (public, every_file, ["planol.png"])
    for code in (AC14, "website.help"):  # la biblioteca és de qui puja fotos o en tria
        client = admin_client(only(make_admin, code))
        assert client.get(url("library_activities")).status_code == 404
        assert client.get(url("library_activity", activity.pk)).status_code == 404


def test_an_internal_photo_has_no_miniature_and_opening_it_is_recorded(admin, photos, activity):
    client = admin_client(admin)
    html = client.get(url("library_activity", activity.pk)).content.decode()
    assert url("photo", ref(photos["ok"])) in html
    assert url("photo", ref(photos["no_consent"])) not in html
    assert "Persones, sense consentiment" in html and "D'un comentari" in html
    before = AuditEntry.objects.count()
    file = reverse("administration:private_file", args=[photos["no_consent"].file_id])
    assert file in html and client.get(file).status_code == 200
    assert AuditEntry.objects.count() > before


def test_the_folder_is_read_only(admin, activity):
    client = admin_client(admin)
    for address in (url("library_activities"), url("library_activity", activity.pk)):
        assert client.post(address).status_code == 405
        main = client.get(address).content.decode().split("<main")[1].split("</main>")[0]
        assert "<form" not in main and "<button" not in main


def test_one_that_is_no_longer_publishable_leaves_at_once(make_admin, manager, photos, activity):
    account = only(make_admin, WP3)
    environment_photos.retire(photos["ok"], by=manager, reason="Motiu inventat")
    assert seen(account, activity)[0] == {ref(photos["consent"])}
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=False)  # P-41
    client = admin_client(account)
    assert list(client.get(url("library_activities")).context["page"]) == []
    assert client.get(url("library_activity", activity.pk)).status_code == 404
    # Els comentaris no depenen d'aquest interruptor; les fotos dels resultats, sí.
    assert [photo.comment for photo in photo_folders.photos(manager, activity)] == [True]


def test_it_says_where_an_activity_photo_is_used(admin, photos, activity):
    page = _page(admin)
    pages.publish_page(page, [{"kind": "image", "media": ref(photos["ok"])}], admin)
    rows = admin_client(admin).get(url("library_activity", activity.pk)).context["photos"]
    uses = {photo.ref: [use.label for use in uses] for photo, _text, uses in rows if photo.ref}
    assert uses == {ref(photos["ok"]): ["Pàgina «Proves»"], ref(photos["consent"]): []}


def test_the_folders_do_not_query_more_with_more_photos(admin, manager, activity):
    client = admin_client(admin)

    def queries():
        with CaptureQueriesContext(connection) as found:
            assert client.get(url("library_activity", activity.pk)).status_code == 200
            assert client.get(url("library_activities")).status_code == 200
        return len(found)

    queries()
    before = queries()
    for _ in range(6):
        environment_photos.mark_publishable(upload(activity, manager), by=manager)
    env_outing(manager, title="Sense fotos inventada")
    assert queries() == before
