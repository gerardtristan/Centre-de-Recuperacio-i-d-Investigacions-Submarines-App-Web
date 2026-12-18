"""T-DX-316 (respostes del propietari, 18/12/2026): la marca de versió del peu, només on s'encén i
només amb un commit vàlid."""

import pytest
from django.urls import reverse

from apps.core.version import version_stamp

pytestmark = pytest.mark.django_db

LOGIN = reverse("accounts:login")


@pytest.fixture
def stamp(settings):
    settings.SHOW_VERSION_STAMP = True
    settings.APP_COMMIT = "a1b2c3d"
    settings.APP_BUILT_AT = "18/12/2026"
    return settings


def test_the_stamp_has_the_short_commit_and_the_date(stamp, client):
    html = client.get(LOGIN).content.decode()
    assert (
        '<p class="marca-versio">' in html and ">a1b2c3d</span>" in html and "· 18/12/2026" in html
    )


def test_it_is_off_unless_the_environment_turns_it_on(stamp, client):
    stamp.SHOW_VERSION_STAMP = False
    assert "marca-versio" not in client.get(LOGIN).content.decode()


@pytest.mark.parametrize("commit", ["", "no-es-un-commit", "<script>", "XYZ123"])
def test_without_a_valid_commit_nothing_is_shown(stamp, client, commit):
    stamp.APP_COMMIT = commit
    assert version_stamp(None) == {}
    assert "marca-versio" not in client.get(LOGIN).content.decode()


def test_a_strange_date_is_dropped_but_the_commit_stays(stamp):
    stamp.APP_BUILT_AT = "<b>avui</b>"
    assert version_stamp(None) == {"version_stamp": {"commit": "a1b2c3d", "date": ""}}
