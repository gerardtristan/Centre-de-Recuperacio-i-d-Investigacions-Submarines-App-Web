"""La web viva a la demo (R18-14, P-1110, decisions 106, 107 i 126): `seed_demo_data` publica les
pàgines inicials i encén la portada i les fotos (P-1130 B) només a desenvolupament amb DEBUG i a
l'entorn de proves; a producció no publica res ni encén cap interruptor, i no en canvia cap altre.
Només dades inventades i les fotos que ja són al repositori."""

import json
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.urls import reverse

from apps.activities.models import EnvironmentalPhoto
from apps.core import business_settings
from apps.core.management.commands.seed_demo_data import is_demo_environment
from apps.core.models import Person, Role, SettingVersion
from apps.core.tests.conftest import loaded_demo, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_seed_demo_data_staging import staging
from apps.website import demo_data, initial_pages, pages
from apps.website.models import MediaAsset, Page
from apps.website.public_pages import HOME_ENABLED
from apps.website.render import IMAGES

pytestmark = pytest.mark.django_db
DEV = override_settings(SETTINGS_MODULE="config.settings.dev", DEBUG=True)
SLUGS = [p["slug"] for p in json.loads(initial_pages.DATA.read_text(encoding="utf-8"))["pages"]]


def run(tmp_path):
    out = StringIO()
    call_command("seed_demo_data", "--cluber-file", str(tmp_path / "c.csv"), stdout=out)
    return out.getvalue()


def published():
    return set(Page.objects.filter(status=Page.Status.PUBLISHED).values_list("slug", flat=True))


class TestLoadedDemo:
    @pytest.fixture(scope="class")
    @classmethod
    def demo(cls, django_db_setup, django_db_blocker, tmp_path_factory):
        with django_db_blocker.unblock():
            assert not business_settings.get(HOME_ENABLED)
        with loaded_demo(django_db_blocker, tmp_path_factory.mktemp("demo")) as demo:
            yield demo

    def test_the_demo_publishes_the_initial_pages_and_turns_the_home_on(self, demo, client):
        assert published() == set(SLUGS)  # totes, també les d'avís legal i galetes (demo)
        assert business_settings.get(HOME_ENABLED) is True
        assert f"Web pública: {len(SLUGS)} pàgines publicades i la portada encesa." in demo.output
        assert "No s'han pogut publicar" not in demo.output
        # Una persona sense sessió veu la web: la portada a `/` i una pàgina pel seu nom.
        home = client.get("/")
        assert home.status_code == 200 and b"Qui som" in home.content
        assert client.get("/avis-legal/").status_code == 200

    def test_only_the_home_and_the_photo_switches_change(self, demo):
        changed = set(SettingVersion.objects.values_list("setting__key", flat=True))
        assert changed == {HOME_ENABLED, IMAGES}
        for key in ("website.youtube_enabled", "website.newsletter_enabled",
                    "website.contact_enabled",
                    "website.review_flow_enabled"):  # fmt: skip
            assert business_settings.get(key) is False, key

    def test_the_photos_are_the_ones_already_in_the_repository_with_their_permission(
        self, demo, client
    ):
        """P-1130 B: la web surt amb les fotos del club que ja són al repositori, i cap altra."""
        assets = MediaAsset.objects.all()
        known = demo_data._entries((demo_data.PHOTOS / "fotos.yml").read_text(encoding="utf-8"))
        assert sorted(a.alt_text for a in assets) == sorted(entry["alt"][:300] for entry in known)
        assert not EnvironmentalPhoto.objects.exists()
        photo = pages.current_version(Page.objects.get(slug="inici")).blocks[0]["media"]
        assert photo in client.get("/").content.decode()
        assert client.get(reverse("website:media", args=[photo])).status_code == 200
        for asset in assets:
            assert "decisió 107" in asset.licence_note and asset.alt_text and asset.author
            assert not asset.shows_people or asset.people_consent


@pytest.mark.parametrize("module", ["config.settings.prod", "config.settings.base", None])
def test_in_production_the_command_refuses_and_publishes_nothing(module, tmp_path):
    with override_settings(SETTINGS_MODULE=module, DEBUG=False), pytest.raises(CommandError):
        run(tmp_path)
    assert not published() and not Person.objects.exists()  # les de la `0002` són esborranys
    assert not SettingVersion.objects.exists() and not business_settings.get(HOME_ENABLED)
    assert business_settings.get(IMAGES) is False


def test_without_the_demo_guard_the_web_step_does_nothing(make_admin):  # noqa: F811
    admin = make_admin(Role.Code.ADMINISTRATOR)
    initial_pages.load(admin, {})  # les pàgines, en esborrany
    assert demo_data.publish_initial_pages(admin, allowed=False) == {
        "published": 0, "failed": [], "home": False,
    }  # fmt: skip
    assert not published() and business_settings.get(HOME_ENABLED) is False
    assert business_settings.get(IMAGES) is False
    assert not SettingVersion.objects.exists()


def test_the_guard_is_the_one_of_the_command():
    cases = [("config.settings.dev", True, True), ("config.settings.test", True, True),
             ("config.settings.dev", False, False), ("config.settings.prod", True, False),
             ("config.settings.prod", False, False), (None, True, False)]  # fmt: skip
    for module, debug, expected in cases:
        with override_settings(SETTINGS_MODULE=module, DEBUG=debug):
            assert is_demo_environment() is expected, (module, debug)
    with staging():
        assert is_demo_environment() is True
    with staging(DEMO_DATA_ALLOWED=False):
        assert is_demo_environment() is False


def test_staging_publishes_too(tmp_path):
    with staging():
        run(tmp_path)
    assert published() == set(SLUGS) and business_settings.get(HOME_ENABLED) is True


def test_a_page_that_cannot_be_published_stays_a_draft_and_is_reported(make_admin):  # noqa: F811
    admin = make_admin(Role.Code.ADMINISTRATOR)
    initial_pages.load(admin, {})  # sense fotos: els blocs d'imatge no es poden publicar
    result = demo_data.publish_initial_pages(admin, allowed=True)
    assert set(result["failed"]) | published() == set(SLUGS)
    assert result["failed"] and pages.draft_state(Page.objects.get(slug=result["failed"][0]))[0]
