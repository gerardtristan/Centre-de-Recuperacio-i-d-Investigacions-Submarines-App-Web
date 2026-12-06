"""El vídeo propi per trossos (T-M07-23b; P-774): `website:media` respon a `Range: bytes=…` amb
206, `Content-Range`, `Accept-Ranges` i la mida del tros, perquè Safari de l'iPhone el pugui
reproduir. Una capçalera mal formada, amb diversos rangs o amb `If-Range` es serveix sencera amb
200 (RFC 9110 §14.2); fora del fitxer, 416. Es mantenen els permisos i les capçaleres de sempre.
Només dades inventades."""

import io

import pytest
from django.urls import reverse

from apps.core.models import Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import help as faq
from apps.website import media
from apps.website.tests.test_media_07 import COMPLETE
from apps.website.tests.test_tutorial_video_10c import admin, on  # noqa: F401 (fixture)
from apps.website.tests.test_video_23 import _mp4

pytestmark = pytest.mark.django_db
DATA = b"\x00\x00\x00\x18ftypmp42" + bytes(range(256)) * 4  # 1036 bytes inventats
SIZE = len(DATA)


@pytest.fixture
def video(admin):  # noqa: F811
    on(media.VIDEO_UPLOADS)
    asset = media.upload_video(_mp4(DATA), actor=admin, alt_text="Vídeo", shows_people=False,
                               **COMPLETE)  # fmt: skip
    faq.save_tutorial(None, actor=admin, title="Com pagar", slug="pagar", steps="Prem «Paga».",
                      video=asset, published=True)  # fmt: skip
    on("website.public_images_enabled")
    return reverse("website:media", args=[asset.key])


def body(response):
    return b"".join(response.streaming_content)


def test_without_range_the_whole_video_comes_with_accept_ranges(client, video):
    response = client.get(video)
    assert response.status_code == 200 and body(response) == DATA
    assert response["Accept-Ranges"] == "bytes" and response["Content-Length"] == str(SIZE)
    assert response["Content-Type"] == media.MP4
    assert response["X-Content-Type-Options"] == "nosniff"
    assert "no-cache" in response["Cache-Control"]
    assert response["Content-Disposition"].startswith("inline")


@pytest.mark.parametrize(
    ("header", "start", "end"),
    [
        ("bytes=0-", 0, SIZE - 1),
        ("bytes=100-199", 100, 199),
        ("bytes=-500", SIZE - 500, SIZE - 1),
        ("bytes=1000-99999", 1000, SIZE - 1),  # la fi passa del fitxer: s'escurça
        ("bytes=-5000", 0, SIZE - 1),  # el sufix és més llarg que el fitxer: sencer
        ("bytes=1035-1035", 1035, 1035),
        ("Bytes=0-9", 0, 9),  # la unitat no distingeix majúscules (RFC 9110)
    ],
)
def test_a_range_gives_206_with_only_that_piece(client, video, header, start, end):
    whole = client.get(video)
    response = client.get(video, HTTP_RANGE=header)
    assert response.status_code == 206
    assert body(response) == DATA[start : end + 1]
    assert response["Content-Range"] == f"bytes {start}-{end}/{SIZE}"
    assert response["Content-Length"] == str(end - start + 1)
    assert response["Accept-Ranges"] == "bytes"
    for same in ("Content-Type", "X-Content-Type-Options", "Cache-Control", "Content-Disposition"):
        assert response[same] == whole[same]


@pytest.mark.parametrize("header", [f"bytes={SIZE}-", "bytes=5000-6000", "bytes=-0"])
def test_a_range_outside_the_file_gives_416(client, video, header):
    response = client.get(video, HTTP_RANGE=header)
    assert response.status_code == 416
    assert response["Content-Range"] == f"bytes */{SIZE}"
    assert response["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize(
    "header",
    [
        "bytes=0-1,5-9",
        "items=0-1",
        "bytes=9-3",
        "bytes=abc",
        "bytes=-",
        "bytes= 1-2",
        "bytes=" + "1" * 5000 + "-",
    ],  # massa xifres: `int()` aixecaria ValueError (500)
)
def test_a_malformed_or_multiple_range_is_served_whole(client, video, header):
    response = client.get(video, HTTP_RANGE=header)
    assert response.status_code == 200 and body(response) == DATA


def test_if_range_without_validators_is_served_whole(client, video):
    response = client.get(video, HTTP_RANGE="bytes=0-9", HTTP_IF_RANGE='"una-etiqueta"')
    assert response.status_code == 200 and body(response) == DATA


def test_head_announces_ranges(client, video):
    response = client.head(video)
    assert response.status_code == 200 and response["Accept-Ranges"] == "bytes"
    assert response["Content-Length"] == str(SIZE)
    partial = client.head(video, HTTP_RANGE="bytes=100-199")
    assert partial.status_code == 206 and partial["Content-Range"] == f"bytes 100-199/{SIZE}"


def test_the_checks_still_apply_with_a_range(client, video, admin):  # noqa: F811
    assert client.post(video, HTTP_RANGE="bytes=0-9").status_code == 405
    on_off = "website.public_images_enabled"
    Setting.objects.filter(key=on_off).update(initial_value=False)
    assert client.get(video, HTTP_RANGE="bytes=0-9").status_code == 404  # apagat (D2)
    Setting.objects.filter(key=on_off).update(initial_value=True)
    unknown = reverse("website:media", args=["00000000-0000-4000-8000-000000000000"])
    assert client.get(unknown, HTTP_RANGE="bytes=0-9").status_code == 404
    loose = media.upload_video(_mp4(DATA), actor=admin, alt_text="Solt", shows_people=False,
                               **COMPLETE)  # fmt: skip
    loose_url = reverse("website:media", args=[loose.key])  # no surt en cap pàgina publicada
    assert client.get(loose_url, HTTP_RANGE="bytes=0-9").status_code == 404


def test_object_storage_reads_only_the_piece(monkeypatch):
    """A Scaleway, un GET amb `Range` a l'objecte, sense baixar-lo sencer (`S3File` el baixaria
    tot en llegir o fer `seek`)."""
    asked = []

    class S3Object:
        def get(self, Range):
            asked.append(Range)
            first, last = (int(n) for n in Range.removeprefix("bytes=").split("-"))
            return {"Body": io.BytesIO(DATA[first : last + 1])}

    class S3File:
        obj = S3Object()

        def seek(self, *args):
            raise AssertionError("baixaria l'objecte sencer")

        read = seek

    class Storage:
        def open(self, name, mode):
            return S3File()

    monkeypatch.setattr(media, "storages", {"private": Storage()})
    reader = media.open_range(media.MediaAsset(storage_key="clau"), 100, 100)
    assert reader.read() == DATA[100:200] and asked == ["bytes=100-199"]


def test_the_whole_video_is_also_read_in_pieces_from_object_storage(client, admin, monkeypatch):  # noqa: F811
    """P-834 (B): sense `Range`, el 200 també fa servir el lector per trossos; a Scaleway, un GET
    amb `Range` de tot el fitxer llegit en blocs, sense baixar l'objecte sencer d'una vegada."""
    big = b"\x00\x00\x00\x18ftypmp42" + bytes(range(256)) * 800  # 204812 bytes inventats
    on(media.VIDEO_UPLOADS)
    asset = media.upload_video(_mp4(big), actor=admin, alt_text="Vídeo", shows_people=False,
                               **COMPLETE)  # fmt: skip
    faq.save_tutorial(None, actor=admin, title="Gran", slug="gran", steps="Prem «Paga».",
                      video=asset, published=True)  # fmt: skip
    on("website.public_images_enabled")
    asked, reads = [], []

    class Body(io.BytesIO):
        def read(self, size=-1):
            reads.append(size)
            return super().read(size)

    class S3Object:
        def get(self, Range):
            asked.append(Range)
            first, last = (int(n) for n in Range.removeprefix("bytes=").split("-"))
            return {"Body": Body(big[first : last + 1])}

    class S3File:
        obj = S3Object()

        def seek(self, *args):
            raise AssertionError("baixaria l'objecte sencer")

        read = tell = seek

    class Storage:
        def open(self, name, mode):
            return S3File()

        def size(self, name):
            return len(big)

    monkeypatch.setattr(media, "storages", {"private": Storage()})
    response = client.get(reverse("website:media", args=[asset.key]))
    assert response.status_code == 200 and body(response) == big
    assert response["Content-Length"] == str(len(big)) and response["Accept-Ranges"] == "bytes"
    assert asked == [f"bytes=0-{len(big) - 1}"]
    assert len(reads) > 1 and all(0 < size <= 64 * 1024 for size in reads)
