"""Pujades de la web (T-M07-07b i ENC-161; RN-M07-19; CA-M07-28): JPEG, PNG i WebP (i PDF),
comprovades pel contingut i tornades a codificar sense EXIF ni GPS; un HEIC es rebutja i es demana
en JPG (P-1374); mida màxima; PDF com a descàrrega; punt focal; mides en WebP. Fitxers inventats."""

import io
import struct

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image, WebPImagePlugin

from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import media, pages
from apps.website.models import MediaAsset, Page, PageVersion
from apps.website.tests.test_pdf_enc065 import plain_pdf

pytestmark = pytest.mark.django_db
COMPLETE = {"author": "Autora Inventada", "licence_note": "Cedida al club"}
GPS_IFD = 0x8825


@pytest.fixture
def editor(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def picture(fmt="JPEG", size=(1000, 600), gps=True) -> bytes:
    exif = Image.Exif()
    exif[0x010F] = "Fabricant inventat"
    if gps:
        exif.get_ifd(GPS_IFD)[1] = "N"
        exif.get_ifd(GPS_IFD)[2] = (41.0, 23.0, 0.0)
    out = io.BytesIO()
    Image.new("RGB", size, (30, 90, 140)).save(out, fmt, exif=exif)
    return out.getvalue()


def upload(editor, name, content, **details):
    return media.upload(SimpleUploadedFile(name, content), actor=editor, alt_text="Una barca",
                        shows_people=False, **{**COMPLETE, **details})  # fmt: skip


def stored(asset, width=""):
    with media.open_content(asset, width) as handle:
        return handle.read()


def test_ca_m07_28_a_jpeg_with_gps_is_stored_without_exif_or_gps(editor):
    source = picture()
    assert Image.open(io.BytesIO(source)).getexif().get_ifd(GPS_IFD)  # la prova és vàlida
    asset = upload(editor, "foto.jpg", source)
    image = Image.open(io.BytesIO(stored(asset)))
    assert image.format == "JPEG" and not image.getexif()
    assert b"Fabricant inventat" not in stored(asset)


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("dibuix.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><script>x()</script></svg>'),
        ("dibuix.png", b'<svg xmlns="http://www.w3.org/2000/svg"></svg>'),  # extensió falsa
        ("foto.jpg", picture("PNG")),  # PNG amb extensió de JPEG
        ("foto.png", b"\x89PNG\r\n\x1a\n" + b"no es cap imatge" * 10),  # capçalera sola
        ("foto.webp", b"RIFF\x00\x00\x00\x00WEBPVP8 " + b"no es cap imatge" * 10),
    ],
)
def test_ca_m07_28_svg_false_extensions_and_broken_images_are_rejected(editor, name, content):
    with pytest.raises(ValidationError):
        upload(editor, name, content)
    assert not MediaAsset.objects.exists()


def heic_with_gps() -> bytes:
    """Un HEIC mínim i inventat: la capçalera, i un EXIF amb ubicació a dins."""
    exif = Image.Exif()
    exif.get_ifd(GPS_IFD)[1] = "N"
    exif.get_ifd(GPS_IFD)[2] = (41.0, 23.0, 0.0)
    return b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00heicmif1" + exif.tobytes()


def test_enc161_a_heic_with_its_location_is_never_stored_and_says_what_to_do(editor):
    """Criteri 2, amb la P-1374 A: sense poder-la obrir no se'n pot treure la ubicació."""
    with pytest.raises(ValidationError, match="desa-la com a JPG"):
        upload(editor, "IMG_0001.HEIC", heic_with_gps())
    assert not MediaAsset.objects.exists()


XMP = b'<x:xmpmeta xmlns:x="adobe:ns:meta/">Lloc inventat</x:xmpmeta>'


def webp(image, **options) -> bytes:
    exif = Image.Exif()
    exif[0x0112] = 6  # girada: el mòbil la fa de costat i ho apunta
    exif.get_ifd(GPS_IFD)[2] = (41.0, 23.0, 0.0)
    out = io.BytesIO()
    image.save(out, "WEBP", exif=exif, xmp=XMP, **options)
    return out.getvalue()


@pytest.mark.parametrize(
    ("mode", "colour", "stored_type", "fmt"),
    [
        ("RGB", (30, 90, 140), "image/jpeg", "JPEG"),
        ("RGBA", (30, 90, 140, 255), "image/jpeg", "JPEG"),  # opaca: no cal transparència
        ("RGBA", (30, 90, 140, 80), "image/png", "PNG"),
    ],
)
def test_enc161_a_webp_is_turned_cleaned_and_converted(editor, mode, colour, stored_type, fmt):
    source = webp(Image.new(mode, (1000, 600), colour))
    assert b"Lloc inventat" in source and Image.open(io.BytesIO(source)).getexif().get_ifd(GPS_IFD)
    asset = upload(editor, "foto.webp", source)
    image = Image.open(io.BytesIO(stored(asset)))
    assert (asset.content_type, image.format, image.size) == (stored_type, fmt, (600, 1000))
    assert not image.getexif() and b"Lloc inventat" not in stored(asset)
    small = Image.open(io.BytesIO(stored(asset, "480")))
    assert not small.getexif() and b"Lloc inventat" not in stored(asset, "480")


@pytest.mark.parametrize(("fmt", "name"), [("WEBP", "a.webp"), ("PNG", "a.png")])
def test_enc161_only_the_main_image_of_a_file_with_several_is_stored(editor, fmt, name):
    frames = [Image.new("RGB", (60, 40), colour) for colour in ("red", "blue")]
    out = io.BytesIO()
    frames[0].save(out, fmt, save_all=True, append_images=frames[1:], duration=100, lossless=True)
    assert Image.open(io.BytesIO(out.getvalue())).n_frames == 2
    image = Image.open(io.BytesIO(stored(upload(editor, name, out.getvalue()))))
    red, _green, blue = image.convert("RGB").getpixel((30, 20))
    assert getattr(image, "n_frames", 1) == 1 and red > 200 and blue < 50


def test_enc161_a_webp_bomb_is_rejected_before_it_is_decoded(editor, monkeypatch):
    """Una animació de 100 bytes que diu que fa 16.383 x 16.383 px (1 GB): la capçalera n'hi ha
    prou per rebutjar-la."""

    def size(value):
        return struct.pack("<I", value)[:3]

    tiny = io.BytesIO()
    Image.new("RGB", (8, 8)).save(tiny, "WEBP", lossless=True)
    frame = size(0) * 2 + size(7) * 2 + size(100) + b"\0" + tiny.getvalue()[12:]
    body = b"WEBPVP8X" + struct.pack("<I", 10) + b"\x02\0\0\0" + size(16382) * 2
    body += b"ANIM" + struct.pack("<IIH", 6, 0, 0) + b"ANMF" + struct.pack("<I", len(frame)) + frame
    monkeypatch.setattr(WebPImagePlugin.WebPImageFile, "load", lambda self: pytest.fail("oberta"))
    with pytest.raises(ValidationError):
        upload(editor, "bomba.webp", b"RIFF" + struct.pack("<I", len(body)) + body)
    assert not MediaAsset.objects.exists()


def test_the_size_limit_is_the_setting_with_a_fallback_of_10_mb(editor, monkeypatch):
    content = picture(size=(200, 100))
    monkeypatch.setattr(media, "MAX_MB_FALLBACK", len(content) / (1024 * 1024) / 2)
    if Setting.objects.filter(key=media.MAX_MB_KEY).exists():  # quan el carril E creï la clau
        Setting.objects.filter(key=media.MAX_MB_KEY).update(initial_value=0)
    with pytest.raises(ValidationError):
        upload(editor, "foto.jpg", content)
    assert not MediaAsset.objects.exists()


def test_webp_sizes_smaller_than_the_original_are_stored_and_served(editor, client):
    asset = upload(editor, "foto.jpg", picture(size=(1000, 600)))
    assert set(asset.renditions) == {"480", "960"}
    small = Image.open(io.BytesIO(stored(asset, "480")))
    assert small.format == "WEBP" and small.size == (480, 288) and not small.getexif()
    assert upload(editor, "petita.png", picture("PNG", size=(300, 200))).renditions == {}
    Setting.objects.filter(key="website.public_images_enabled").update(initial_value=True)
    pages.publish_page(
        pages.save_page(None, actor=editor, slug="proves", title="Proves")[0],
        [{"kind": "image", "media": str(asset.key)}], editor,
    )  # fmt: skip
    response = client.get(f"/web/fotos/{asset.key}/?w=480")
    assert response["Content-Type"] == "image/webp"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert client.get(f"/web/fotos/{asset.key}/?w=123")["Content-Type"] == "image/jpeg"


def test_a_failed_save_removes_the_sizes_too(editor, monkeypatch):
    storage, saved = storages["private"], []
    real_save = storage.save
    monkeypatch.setattr(
        storage, "save", lambda *a, **k: saved.append(real_save(*a, **k)) or saved[-1]
    )

    def broken(*args, **kwargs):
        raise RuntimeError("base de dades no disponible")

    monkeypatch.setattr(MediaAsset, "save", broken)
    with pytest.raises(RuntimeError):
        upload(editor, "foto.jpg", picture())
    assert len(saved) == 3 and not any(storage.exists(key) for key in saved)


def test_the_focal_point_is_a_detail_with_the_previous_value_recorded(editor):
    asset = upload(editor, "foto.jpg", picture(gps=False))
    assert (asset.focal_x, asset.focal_y) == (50, 50)
    asset = media.update_details(asset, actor=editor, focal_x=20, focal_y=80)
    assert (asset.focal_x, asset.focal_y) == (20, 80)
    with pytest.raises(ValidationError):
        media.update_details(asset, actor=editor, focal_x=101)


PDF = plain_pdf()


@pytest.fixture
def pdfs_on():
    Setting.objects.filter(key=media.PDF_SWITCH).update(initial_value=True)


def test_p691_pdf_uploads_are_switched_off(editor):
    assert Setting.objects.get(key=media.PDF_SWITCH).initial_value is False
    with pytest.raises(ValidationError):
        upload(editor, "horari.pdf", PDF)
    assert not MediaAsset.objects.exists()


def test_each_block_field_takes_only_its_file_type(editor, pdfs_on):
    """`media` i `thumbnail` només imatges; `file` només PDF (revisió de la #620)."""
    image, pdf = upload(editor, "foto.jpg", picture()), upload(editor, "horari.pdf", PDF)
    page = pages.save_page(None, actor=editor, slug="tipus", title="Tipus")[0]
    with pytest.raises(ValidationError):
        pages.publish_page(page, [{"kind": "image", "media": str(pdf.key)}], editor)
    with pytest.raises(ValidationError):
        pages.publish_page(page, [{"kind": "gallery", "media": [str(pdf.key)]}], editor)
    with pytest.raises(ValidationError):
        media.check_publishable(media.block_file_keys([{"kind": "file", "file": str(image.key)}]),
                                kind="file")  # fmt: skip
    with pytest.raises(ValidationError):
        media.check_publishable(media.block_media_keys([{"kind": "video",
                                                         "thumbnail": str(pdf.key)}]))  # fmt: skip
    media.check_publishable([str(pdf.key)], kind="file")
    media.check_publishable([str(image.key)])
    assert not page.versions.exists()


def test_rn_m07_19_a_pdf_is_served_only_as_a_download(editor, client, pdfs_on):
    Setting.objects.filter(key="website.public_images_enabled").update(initial_value=True)
    pdf = upload(editor, "horari.pdf", PDF)
    assert pdf.content_type == "application/pdf" and pdf.renditions == {}
    page = pages.save_page(None, actor=editor, slug="documents", title="Documents")[0]
    # El bloc «file» del catàleg de la 106 el porta la T-M07-04: aquí la versió es crea directa.
    PageVersion.objects.create(
        page=page, number=1, blocks=[{"kind": "file", "file": str(pdf.key)}], published_by=editor
    )
    Page.objects.filter(pk=page.pk).update(status=Page.Status.PUBLISHED)
    response = client.get(f"/web/fotos/{pdf.key}/")
    assert response.status_code == 200
    assert response["Content-Disposition"].startswith("attachment")
    assert response["Content-Type"] == "application/pdf"
    assert response["X-Content-Type-Options"] == "nosniff"
