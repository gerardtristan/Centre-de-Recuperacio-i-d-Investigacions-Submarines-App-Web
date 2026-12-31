"""PDF de la web sense metadades ni contingut actiu (ENC-065; P-691 A, decisió 131; RN-M07-19).
Fitxers i noms inventats."""

import io
import zlib

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
    NumberObject,
    StreamObject,
    TextStringObject,
)

from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import media, pdf_clean, photo_library
from apps.website.models import MediaAsset

AUTHOR = "Autora Inventada"
CODE = "alerta inventada"  # sense punts ni parèntesis: pypdf els escriu escapats
ATTACHED = "llista de socis"


def name(value):
    return NameObject(value)


def dictionary(**items):
    return DictionaryObject({name(f"/{key}"): value for key, value in items.items()})


def stream(text, **items):
    result = DecodedStreamObject()
    result.set_data(text.encode())
    result.update(dictionary(**items))
    return result


def annotation(subtype, **items):
    rect = ArrayObject(NumberObject(n) for n in (0, 0, 20, 20))
    return dictionary(Type=name("/Annot"), Subtype=name(subtype), Rect=rect, **items)


def plain_pdf(**writer_options) -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(200, 200)
    if writer_options:
        writer.encrypt(**writer_options)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def full_pdf() -> bytes:
    """Tot el que s'ha de treure (`AUTHOR`, `CODE`) i el que s'ha de quedar."""
    writer = PdfWriter()
    page = writer.add_blank_page(200, 200)
    add = writer._add_object
    javascript = dictionary(S=name("/JavaScript"), JS=TextStringObject(f"{CODE} 1"))
    # El tipus de l'acció, en un altre objecte: s'ha de seguir la referència.
    hidden = dictionary(S=add(name("/Launch")), F=TextStringObject(f"{CODE} 2"))
    link = dictionary(S=name("/URI"), URI=TextStringObject("https://cris1954.cat/"), Next=hidden)
    signature = dictionary(Type=name("/Sig"), Name=TextStringObject(AUTHOR),
                           ByteRange=ArrayObject([NumberObject(0)]))  # fmt: skip
    attached = dictionary(F=TextStringObject("notes.txt"),
                          EF=dictionary(F=add(stream(AUTHOR))))  # fmt: skip
    page[name("/Annots")] = ArrayObject(
        add(item)
        for item in (
            annotation("/Link", A=link),
            annotation("/Link", A=javascript),
            annotation("/Text", T=TextStringObject(AUTHOR), Contents=TextStringObject("Una nota")),
            annotation("/FileAttachment", FS=attached),
            annotation("/Widget", T=TextStringObject("camp"), V=add(signature)),
        )
    )
    page[name("/Metadata")] = add(stream(f"<x>{AUTHOR}</x>", Subtype=name("/XML")))
    page[name("/PieceInfo")] = dictionary(Programa=TextStringObject(AUTHOR))
    page[name("/AA")] = dictionary(O=javascript)
    page[name("/Contents")] = add(stream("BT (Horari de la piscina) Tj ET"))
    writer.add_attachment(ATTACHED, AUTHOR.encode())
    names = writer.root_object["/Names"]
    names[name("/JavaScript")] = dictionary(
        Names=ArrayObject([TextStringObject("inici"), add(javascript)])
    )
    writer.root_object[name("/OpenAction")] = javascript
    writer.add_metadata({"/Author": AUTHOR, "/Creator": AUTHOR})
    writer.xmp_metadata = f"<x>{AUTHOR}</x>".encode()
    writer.add_outline_item(title="Primera part", page_number=0)
    writer.root_object[name("/Lang")] = TextStringObject("ca")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def test_p691_the_names_the_attachments_and_the_code_do_not_survive():
    source = full_pdf()
    cleaned = pdf_clean.clean(source)
    for gone in (AUTHOR, CODE, ATTACHED, "/JavaScript", "/EmbeddedFile", "/Metadata", "/Info"):
        assert gone.encode() in source and gone.encode() not in cleaned, gone
    reader = PdfReader(io.BytesIO(cleaned))
    assert not reader.metadata and reader.xmp_metadata is None and not reader.attachments


def test_what_the_reader_sees_stays():
    reader = PdfReader(io.BytesIO(pdf_clean.clean(full_pdf())))
    page = reader.pages[0]
    assert b"Horari de la piscina" in page.get_contents().get_data()
    assert reader.outline[0].title == "Primera part" and reader.root_object["/Lang"] == "ca"
    kinds = [item.get_object()["/Subtype"] for item in page["/Annots"]]
    assert kinds == ["/Link", "/Link", "/Text", "/Widget"]
    link, dead, note, field = (item.get_object() for item in page["/Annots"])
    assert link["/A"]["/URI"] == "https://cris1954.cat/" and "/Next" not in link["/A"]
    assert "/A" not in dead and note["/Contents"] == "Una nota" and field["/T"] == "camp"


def photo_pdf(photo: bytes, filters=None) -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(200, 200)
    image = StreamObject()
    image._data = photo
    image.update(dictionary(Type=name("/XObject"), Subtype=name("/Image"), Width=NumberObject(40),
                            Height=NumberObject(30), ColorSpace=name("/DeviceRGB"),
                            BitsPerComponent=NumberObject(8),
                            Filter=filters or name("/DCTDecode")))  # fmt: skip
    page[name("/Resources")] = dictionary(XObject=dictionary(Foto=writer._add_object(image)))
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def jpeg() -> bytes:
    exif = Image.Exif()
    exif[0x013B] = AUTHOR  # Artist
    exif.get_ifd(0x8825)[1] = "N"  # GPS
    out = io.BytesIO()
    Image.new("RGB", (40, 30), (30, 90, 140)).save(out, "JPEG", exif=exif, comment=AUTHOR.encode())
    return out.getvalue()


@pytest.mark.parametrize("chained", [False, True, "referenced"])
def test_a_photo_inside_the_pdf_loses_its_exif_and_gps_and_nothing_else(chained):
    source = jpeg()
    assert source.count(AUTHOR.encode()) == 2
    if chained:  # la foto, comprimida a més amb Flate
        filters = ArrayObject([name("/FlateDecode"), name("/DCTDecode")])
        document = photo_pdf(zlib.compress(source), filters)
        if chained == "referenced":  # els noms dels filtres, en uns altres objectes
            writer = PdfWriter(clone_from=io.BytesIO(document))
            photo = writer.pages[0]["/Resources"]["/XObject"]["/Foto"]
            photo[name("/Filter")] = ArrayObject(writer._add_object(each) for each in filters)
            out = io.BytesIO()
            writer.write(out)
            document = out.getvalue()
        cleaned = pdf_clean.clean(document)
    else:
        cleaned = pdf_clean.clean(photo_pdf(source))
    stored = PdfReader(io.BytesIO(cleaned)).pages[0]["/Resources"]["/XObject"]["/Foto"].get_data()
    assert AUTHOR.encode() not in stored
    before, after = Image.open(io.BytesIO(source)), Image.open(io.BytesIO(stored))
    assert not after.getexif() and before.tobytes() == after.tobytes()


def test_a_second_photo_after_the_first_does_not_stay_in_the_pdf():
    """Alguns mòbils n'enganxen una altra al final, amb el seu GPS. En el procés a part, com a la
    web."""
    source = photo_pdf(jpeg() + jpeg())
    assert source.count(AUTHOR.encode()) == 4
    cleaned = media._clean_pdf(source)
    assert AUTHOR.encode() not in cleaned and b"Exif" not in cleaned
    stored = PdfReader(io.BytesIO(cleaned)).pages[0]["/Resources"]["/XObject"]["/Foto"].get_data()
    assert Image.open(io.BytesIO(stored)).tobytes() == Image.open(io.BytesIO(jpeg())).tobytes()


def inline_pdf(where: str, filters: str) -> bytes:
    """La foto, escrita dins del contingut i no com un objecte a part."""
    code = b"q BI /W 40 /H 30 /CS /RGB /BPC 8 /F %s ID " % filters.encode() + jpeg() + b" EI Q"
    content = StreamObject()
    content._data = zlib.compress(code)
    content[name("/Filter")] = name("/FlateDecode")
    writer = PdfWriter()
    page = writer.add_blank_page(200, 200)
    if where == "form":
        box = ArrayObject(NumberObject(n) for n in (0, 0, 9, 9))
        content.update(dictionary(Type=name("/XObject"), Subtype=name("/Form"), BBox=box))
        page[name("/Resources")] = dictionary(XObject=dictionary(F0=writer._add_object(content)))
    else:
        page[name("/Contents")] = ArrayObject([writer._add_object(content)])
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


@pytest.mark.django_db
@pytest.mark.parametrize("where", ["page", "form"])
@pytest.mark.parametrize("filters", ["/DCT", "[/DCTDecode]", "[/A85 /DCT]"])
def test_a_photo_written_inside_the_page_is_rejected_with_what_to_do(editor, where, filters):
    with pytest.raises(ValidationError, match="imprimeix-lo a PDF"):
        upload(editor, inline_pdf(where, filters))
    assert not MediaAsset.objects.exists()


def test_a_word_or_a_name_like_the_filter_is_not_a_photo():
    writer = PdfWriter()
    page = writer.add_blank_page(200, 200)
    page[name("/Contents")] = writer._add_object(stream("BT (DCT) Tj ET /DCT1 Do"))
    out = io.BytesIO()
    writer.write(out)
    assert pdf_clean.clean(out.getvalue())


def test_an_earlier_version_kept_inside_the_file_is_not_copied():
    first = full_pdf()
    writer = PdfWriter(io.BytesIO(first), incremental=True)
    writer.metadata = {"/Title": "Horari"}
    out = io.BytesIO()
    writer.write(out)
    assert out.getvalue().startswith(first)
    assert AUTHOR.encode() not in pdf_clean.clean(out.getvalue())


@pytest.fixture
def editor(make_admin):  # noqa: F811
    Setting.objects.filter(key=media.PDF_SWITCH).update(initial_value=True)
    return make_admin(Role.Code.ADMINISTRATOR)


def upload(editor, content):
    return media.upload(SimpleUploadedFile("horari.pdf", content), actor=editor, alt_text="Horari",
                        shows_people=False)  # fmt: skip


@pytest.mark.django_db
def test_ca_m07_28_an_uploaded_pdf_is_stored_clean(editor):
    asset = upload(editor, full_pdf())
    with media.open_content(asset) as handle:
        content = handle.read()
    assert AUTHOR.encode() not in content and asset.size_bytes == len(content)
    assert len(PdfReader(io.BytesIO(content)).pages) == 1


CORRUPT = {
    "capçalera sola": b"%PDF-1.7\n%inventat\n",
    "tallat": full_pdf()[:300],
    "sense cap pàgina": b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R/Size 3>>\n%%EOF",
    "foto trencada": photo_pdf(b"\xff\xd8\xff\xe1"),
    "imbricat sense fi": b"%PDF-1.4\n1 0 obj" + b"[" * 200_000 + b"\ntrailer<</Root 1 0 R>>\n%%EOF",
}


@pytest.mark.django_db
@pytest.mark.parametrize("content", CORRUPT.values(), ids=CORRUPT)
def test_a_broken_pdf_is_a_clear_error_and_nothing_is_stored(editor, content):
    with pytest.raises(ValidationError, match="malmès"):
        upload(editor, content)
    assert not MediaAsset.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("password", ["", "contrasenya-de-proves-1954"])
def test_a_protected_pdf_is_rejected_even_without_an_opening_password(editor, password):
    source = plain_pdf(user_password=password)
    with pytest.raises(ValidationError, match="protegit"):
        upload(editor, source)
    assert not MediaAsset.objects.exists()


@pytest.mark.django_db
def test_a_pdf_that_takes_too_long_is_stopped(editor, monkeypatch):
    monkeypatch.setattr(media, "PDF_SECONDS", 0.01)
    with pytest.raises(ValidationError, match="costa massa"):
        upload(editor, plain_pdf())
    assert not MediaAsset.objects.exists()


@pytest.mark.django_db
def test_a_pdf_over_the_size_limit_is_never_opened(editor, monkeypatch):
    Setting.objects.filter(key=media.MAX_MB_KEY).update(initial_value=0)
    monkeypatch.setattr(media, "_clean_pdf", lambda data: pytest.fail("no s'havia d'obrir"))
    with pytest.raises(ValidationError, match="mida màxima"):
        upload(editor, plain_pdf())


@pytest.mark.django_db
def test_the_photo_library_never_takes_a_pdf(editor):
    """Encara amb els PDF activats: «Fotos» no l'ensenyaria, i no es podria corregir ni retirar."""
    with pytest.raises(ValidationError):
        photo_library.add(SimpleUploadedFile("horari.pdf", full_pdf()), actor=editor,
                          alt_text="Horari", shows_people=False)  # fmt: skip
    assert not MediaAsset.objects.exists()
