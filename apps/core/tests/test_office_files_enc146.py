"""ENC-146, part del nucli: els documents de Word, PowerPoint, Excel i LibreOffice que es poden
adjuntar a un comentari, i el tipus de fitxer privat que els guarda. Els paquets es construeixen
aquí mateix, amb dades inventades: cap binari al repositori."""

import io
import struct
import zipfile
import zlib
from importlib import import_module

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile, TemporaryUploadedFile
from django.http import Http404
from django.urls import reverse

from apps.core import business_settings, files, office_files
from apps.core.models import AuditEntry, PrivateFile, Role, RolePermission, Setting
from apps.members.tests.test_roster import admin_client

DOCX, PPTX, XLSX = (
    next(kind for kind, ext in office_files.EXTENSIONS.items() if ext == {name})
    for name in (".docx", ".pptx", ".xlsx")
)
ODT, ODP, ODS = (
    next(kind for kind, ext in office_files.EXTENSIONS.items() if ext == {name})
    for name in (".odt", ".odp", ".ods")
)
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
OLE = office_files.OLE_MAGIC + b"\x00" * 64
EXE = b"MZ\x90\x00" + b"\x00" * 64
KIND = PrivateFile.Kind.ACTIVITY_FILE


def pack(parts, compression=zipfile.ZIP_DEFLATED):
    """`parts`: parelles (nom, contingut), per poder repetir un nom."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression) as package:
        for name, content in parts:
            package.writestr(name, content)
    return out.getvalue()


def content_types(*types, prologue=""):
    overrides = "".join(
        f'<Override PartName="/p{i}" ContentType="{t}"/>' for i, t in enumerate(types)
    )
    return (
        f'<?xml version="1.0"?>{prologue}<Types xmlns="http://schemas.openxmlformats.org/package/'
        f'2006/content-types">{overrides}</Types>'
    )


def ooxml(kind=DOCX, extra=(), types=(), **options):
    return pack(
        [
            ("[Content_Types].xml", content_types(f"{kind}.main+xml", *types)),
            ("_rels/.rels", "<Relationships/>"),
            ("word/document.xml", "<document>Neteja de la cala</document>"),
            *extra,
        ],
        **options,
    )


def odf(kind=ODT, extra=(), manifest="<m:file-entry/>"):
    return pack(
        [
            ("mimetype", kind),
            ("content.xml", "<content>Neteja de la cala</content>"),
            ("Configurations2/", ""),
            ("META-INF/manifest.xml", f'<m:manifest xmlns:m="urn:m">{manifest}</m:manifest>'),
            *extra,
        ]
    )


def validate(name, content, allowed=files.ACTIVITY_FILE_TYPES):
    return files.validate_upload(SimpleUploadedFile(name, content), allowed=allowed)


def rejected(name, content, code, text, **kwargs):
    with pytest.raises(ValidationError) as error:
        validate(name, content, **kwargs)
    assert (error.value.code, text in error.value.messages[0]) == (code, True), error.value.messages


VALID = [
    ("memoria.docx", ooxml(DOCX), DOCX),
    ("memoria.DOCX", ooxml(DOCX), DOCX),
    ("xerrada.pptx", ooxml(PPTX), PPTX),
    ("dades.xlsx", ooxml(XLSX), XLSX),
    ("memoria.odt", odf(ODT), ODT),
    ("xerrada.odp", odf(ODP), ODP),
    ("dades.ods", odf(ODS), ODS),
]


# --- El que s'admet ---------------------------------------------------------------------------


@pytest.mark.parametrize(("name", "content", "expected"), VALID)
def test_office_documents_are_recognised_by_what_the_package_declares(name, content, expected):
    upload = SimpleUploadedFile(name, content)
    assert files.validate_upload(upload, allowed=files.ACTIVITY_FILE_TYPES) == expected
    assert upload.read() == content  # torna amb el fitxer al començament


def test_real_workbooks_and_exports_pass():
    """Un full d'openpyxl, amb una imatge i el full d'impressió binari que hi posa l'Excel."""
    from openpyxl import Workbook

    out, book = io.BytesIO(), Workbook()
    for row in range(2000):
        book.active.append([row, "Cala Montgó", 12.5])
    book.save(out)
    assert validate("dades.xlsx", out.getvalue()) == XLSX
    extra = [("xl/media/image1.png", PNG), ("xl/printerSettings/printerSettings1.bin", b"H\x00P")]
    assert validate("dades.xlsx", ooxml(XLSX, extra)) == XLSX


def test_a_chart_with_its_own_workbook_passes():
    chart = [("ppt/embeddings/Microsoft_Excel_Sheet.xlsx", ooxml(XLSX))]
    assert validate("xerrada.pptx", ooxml(PPTX, chart)) == PPTX


def test_a_large_upload_kept_on_disk_is_checked_too():
    with TemporaryUploadedFile("memoria.docx", "", 0, None) as upload:
        upload.write(ooxml())
        upload.size = upload.tell()
        assert files.validate_upload(upload, allowed=files.ACTIVITY_FILE_TYPES) == DOCX


@pytest.mark.parametrize(
    ("name", "content", "expected"),
    [
        ("foto.png", PNG, "image/png"),
        ("acta.pdf", b"%PDF-1.7\n", "application/pdf"),
        ("notes.txt", "Aigua tèrbola".encode(), "text/plain"),
        ("dades.csv", "espècie;nombre\n".encode(), "text/csv"),
    ],
)
def test_the_other_formats_of_a_comment(name, content, expected):
    assert validate(name, content) == expected


def test_a_letter_cut_at_the_first_64_kb_is_still_text():
    """Error trobat pel camí: un CSV llarg es rebutjava si el tall queia al mig d'una lletra."""
    content = b"a" * (64 * 1024 - 1) + "è;1\n".encode()
    assert validate("dades.csv", content, allowed=files.IMPORT_TYPES) == "text/csv"


# --- El que no canvia -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "allowed",
    [files.UPLOAD_TYPES, files.IMPORT_TYPES, files.BANK_STATEMENT_TYPES, files.BANK_RETURNS_TYPES],
)
@pytest.mark.parametrize(("name", "content", "_expected"), VALID)
def test_where_nobody_asks_for_them_they_are_rejected_as_before(name, content, _expected, allowed):
    rejected(name, content, "type", "Aquest tipus de fitxer no és permès.", allowed=allowed)


def test_the_callers_of_today_do_not_ask_for_them():
    from apps.activities import card_photos, environment_photos, research_documents
    from apps.expenses import documents
    from apps.website import media

    assert files.UPLOAD_TYPES == {
        "application/pdf", "image/jpeg", "image/png", "image/webp", "image/heic",
    }  # fmt: skip
    for allowed in (
        card_photos.PHOTO_TYPES, environment_photos.PHOTO_TYPES, research_documents.DOCUMENT_TYPES,
        documents.DOCUMENT_TYPES, media.UPLOAD_TYPES,
    ):  # fmt: skip
        assert office_files.TYPES.isdisjoint(allowed)


def test_only_the_active_formats_enter():
    allowed = files.UPLOAD_TYPES | {DOCX}
    assert validate("memoria.docx", ooxml(), allowed=allowed) == DOCX
    rejected("dades.xlsx", ooxml(XLSX), "type", "no és permès", allowed=allowed)


# --- El que es rebutja, i per què -------------------------------------------------------------

MACRO_TYPE = "application/vnd.ms-word.document.macroEnabled.main+xml"


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("memoria.docx", ooxml(extra=[("word/vbaProject.bin", OLE)])),
        ("memoria.docx", ooxml(extra=[("word/VBAPROJECT.BIN", b"x")])),
        ("memoria.docx", ooxml(types=["application/vnd.ms-office.vbaProject"])),
        ("dades.xlsx", ooxml(XLSX, types=["application/vnd.ms-excel.macrosheet+xml"])),
        ("memoria.docm", pack([("[Content_Types].xml", content_types(MACRO_TYPE))])),
        ("memoria.docx", pack([("[Content_Types].xml", content_types(MACRO_TYPE))])),
        ("memoria.odt", odf(extra=[("Basic/Standard/Module1.xml", "<module/>")])),
        ("memoria.odt", odf(extra=[("Scripts/python/hola.py", "print()")])),
        ("memoria.odt", odf(extra=[("./Basic/Standard/Module1.xml", "<module/>")])),
        ("memoria.odt", odf(extra=[("Object 1/Basic/Standard/Module1.xml", "<module/>")])),
        ("memoria.odt", odf(extra=[("Object 1/Scripts/python/hola.py", "print()")])),
        (
            "x.pptx",
            ooxml(PPTX, [("ppt/embeddings/a.xlsx", ooxml(XLSX, [("vbaProject.bin", OLE)]))]),
        ),
    ],
)
def test_macros_are_rejected(name, content):
    rejected(name, content, "macros", "porta macros")


def _library(root, inside=""):
    return (
        f'<!DOCTYPE l:{root} PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "{root}.dtd">'
        f'<l:{root} xmlns:l="urn:l" xmlns:x="urn:x">{inside}</l:{root}>'
    )


def test_an_empty_basic_library_passes_and_one_with_a_module_or_a_link_does_not():
    """LibreOffice en pot desar l'índex encara que el document no tingui cap macro."""
    listed = _library("libraries", '<l:library l:name="Standard" l:link="false"/>')
    empty = [("Basic/script-lc.xml", listed), ("Basic/Standard/script-lb.xml", _library("library"))]
    assert validate("memoria.odt", odf(extra=empty)) == ODT
    for bad in (
        ("Basic/Standard/script-lb.xml", _library("library", '<l:element l:name="Module1"/>')),
        ("Basic/script-lc.xml", _library("libraries", '<l:library x:href="file://s/b.xlb"/>')),
    ):
        rejected("memoria.odt", odf(extra=[bad]), "macros", "porta macros")


def _linked(kind, target, mode="External", part="word/_rels/settings.xml.rels"):
    office = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rels = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{office}/{kind}" Target="{target}" TargetMode="{mode}"/>'
        "</Relationships>"
    )
    return ooxml(extra=[(part, rels)])


@pytest.mark.parametrize(
    "kind",
    ["attachedTemplate", "oleObject", "frame", "subDocument", "aFChunk", "package", "control"],
)
@pytest.mark.parametrize(
    "target",
    [
        "http://exemple.invalid/p.dotm",
        "https://exemple.invalid/p.dotm",
        "mhtml:https://exemple.invalid/p.mht!x",
        r"\\servidor\p.dotm",
        "file://servidor/p.dotm",
        "file:///%5C%5Cservidor/p.dotm",
        "file:////servidor/p.dotm",
        "file:///servidor/p.dotm",
        "file:///??/UNC/servidor/p.dotm",
        "file:///C:/%5C%5Cservidor/p.dotm",
        r"file:///C:\\servidor\p.dotm",
        "file:///Users/..//servidor/p.dotm",
        "file:///C:/..//servidor/p.dotm",
    ],
)
def test_what_is_loaded_from_outside_the_file_is_rejected(kind, target):
    document = _linked(kind, target)
    rejected("memoria.docx", document, "external", "que és fora del fitxer")
    chart = ooxml(PPTX, [("ppt/embeddings/a.docx", document)])
    rejected("xerrada.pptx", chart, "external", "que és fora del fitxer")


def test_everything_in_a_rels_folder_is_read_as_links():
    document = _linked("oleObject", "http://exemple.invalid/a", part="word/_rels/settings.xml")
    rejected("memoria.docx", document, "external", "que és fora del fitxer")


@pytest.mark.parametrize(
    ("kind", "target", "mode"),
    [
        ("hyperlink", "https://cris1954.cat/", "External"),
        ("oleObject", "embeddings/a.xlsx", "Internal"),
        ("attachedTemplate", "file:///C:/Users/anna/Plantilles/memoria.dotx", "External"),
        ("attachedTemplate", r"C:\Plantilles\memoria.dotx", "External"),
        ("attachedTemplate", r"file:///C:\Users\anna\La%20meva.dotx", "External"),
        ("attachedTemplate", "file:///Users/anna/Plantilles/memoria.dotx", "External"),
    ],
)
def test_normal_links_and_the_template_of_the_author_pass(kind, target, mode):
    assert validate("memoria.docx", _linked(kind, target, mode)) == DOCX


@pytest.mark.parametrize(
    "extra",
    [
        ("word/embeddings/oleObject1.bin", OLE),
        ("word/embeddings/objecte.bin", b"qualsevol cosa"),
        ("word/activeX/activeX1.xml", "<ocx/>"),
        ("word/media/image1.png", EXE),  # un programa amb nom d'imatge
        ("word/media/image2.png", b"\x7fELF" + b"\x00" * 20),
        ("word/altres.dat", OLE),  # l'objecte, en una carpeta que no toca
    ],
)
def test_embedded_programs_are_rejected(extra):
    rejected("memoria.docx", ooxml(extra=[extra]), "active_content", "un programa o un objecte")
    if "activeX" not in extra[0] and "embeddings" not in extra[0]:
        content = odf(extra=[("Object 1", extra[1])])
        rejected("memoria.odt", content, "active_content", "un programa o un objecte")


def test_activex_declared_under_another_name_is_rejected():
    content = ooxml(types=["application/vnd.ms-office.activeX+xml"])
    rejected("memoria.docx", content, "active_content", "un programa o un objecte")


def test_a_document_inside_a_document_inside_a_document_is_rejected():
    inner = ooxml(XLSX, [("xl/embeddings/b.docx", ooxml())])
    content = ooxml(PPTX, [("ppt/embeddings/a.xlsx", inner)])
    rejected("xerrada.pptx", content, "active_content", "un programa o un objecte")


@pytest.mark.parametrize("name", ["memoria.docx", "memoria.odt", "carpeta.zip"])
@pytest.mark.parametrize(
    "content",
    [
        pack([("foto.png", PNG)]),
        pack([("mimetype", "application/epub+zip")]),
        ooxml(extra=[("mimetype", ODT)]),  # dos formats alhora: cada programa en llegiria un
    ],
)
def test_any_other_zip_is_rejected(name, content):
    rejected(name, content, "not_document", "un paquet comprimit (ZIP)")


XLSB = "application/vnd.ms-excel.sheet.binary.macroEnabled.main"
SLDX = "application/vnd.openxmlformats-officedocument.presentationml.slide.main+xml"
OTT = "application/vnd.oasis.opendocument.text-template"


def test_other_office_formats_say_which_ones_can_be_attached():
    for content in (
        pack([("[Content_Types].xml", content_types(XLSB))]),
        pack([("[Content_Types].xml", content_types(SLDX))]),
        ooxml(types=[f"{XLSX}.main+xml"]),  # diu que és dues coses
        odf(OTT),
    ):
        rejected("memoria.docx", content, "other_format", "un format que no es pot adjuntar")


@pytest.mark.parametrize(
    "inner",
    [
        pack([("[Content_Types].xml", content_types(XLSB))]),
        pack([("[Content_Types].xml", content_types(SLDX))]),
        pack([("foto.png", PNG)]),
        ooxml(XLSX)[:-40],
    ],
)
def test_a_problem_of_the_document_inside_is_told_of_the_one_outside(inner):
    content = ooxml(PPTX, [("ppt/embeddings/a.xlsx", inner)])
    rejected("xerrada.pptx", content, "active_content", "un programa o un objecte")


@pytest.mark.parametrize("name", ["memoria.docx", "dades.xlsx", "memoria.odt", "foto.png"])
def test_a_program_with_the_name_of_a_document_is_rejected(name):
    rejected(name, EXE, "type", "no és el que diu el nom")


def test_a_heic_photo_is_rejected_and_asks_for_a_jpg():
    """P-1304 A: res no en sap treure la ubicació. On ja s'admetia, com sempre."""
    heic = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 8
    rejected("foto.heic", heic, "type", "Desa-la com a JPG")
    assert validate("foto.heic", heic, allowed=files.UPLOAD_TYPES) == "image/heic"


def test_the_name_must_match_the_document():
    rejected("dades.xlsx", ooxml(DOCX), "type", "no és el que diu el nom (.xlsx)")
    rejected("programa.exe", EXE, "type", "Aquest tipus de fitxer no és permès.")
    rejected("dades.csv", "espècie".encode("latin-1") + b";1\n", "type", "UTF-8")


def test_protected_or_old_documents_are_rejected():
    flagged = bytearray(ooxml())
    flagged[6] |= 1  # la marca de xifrat, a la capçalera de la primera part i a l'índex
    flagged[flagged.index(b"PK\x01\x02") + 8] |= 1
    for name, content in [
        ("memoria.docx", OLE),  # el Word desa així els documents amb contrasenya
        ("memoria.doc", OLE),
        ("memoria.docx", bytes(flagged)),
        ("memoria.odt", odf(manifest="<m:file-entry><m:encryption-data/></m:file-entry>")),
    ]:
        rejected(name, content, "protected", "té contrasenya o és d'un format antic")


def _wrong_crc():
    content = ooxml(compression=zipfile.ZIP_STORED)
    return content.replace(b"Neteja de la cala", b"Neteja de la cela")


@pytest.mark.filterwarnings("ignore:Duplicate name")
@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("memoria.docx", ooxml()[:-40]),
        ("memoria.docx", b"PK\x03\x04" + b"\x00" * 40),
        ("memoria.docx", _wrong_crc()),
        ("memoria.docx", pack([("[Content_Types].xml", "<Types")])),
        ("memoria.odt", pack([("mimetype", ODT), ("content.xml", "<a/>")])),  # sense manifest
        ("memoria.docx", ooxml(compression=zipfile.ZIP_BZIP2)),
        ("memoria.docx", ooxml(compression=zipfile.ZIP_LZMA)),
        (
            "memoria.docx",
            pack([("[Content_Types].xml", '<?xml version="1.0" encoding="foo"?><T/>')]),
        ),
        ("memoria.docx", ooxml(extra=[("word/media/", b"contingut amagat")])),
    ],
)
def test_damaged_packages_are_rejected(name, content):
    rejected(name, content, "damaged", "està malmès")


def _split(package):
    """Les parts, l'índex i el final d'un ZIP."""
    size, start = struct.unpack("<2L", package[-10:-2])
    return package[:start], package[start : start + size], package[-22:]


def _end(end, size, start):
    return end[:12] + struct.pack("<2L", size, start) + end[20:]


def _two_indexes():
    """Un índex amb macros a la posició escrita i un de net just abans del final."""
    parts, dirty, _ = _split(ooxml(extra=[("word/vbaProject.bin", OLE)]))
    clean_parts, index, end = _split(ooxml())
    clean, at = bytearray(index), 0
    while at < len(clean):
        (offset,) = struct.unpack_from("<L", clean, at + 42)
        struct.pack_into("<L", clean, at + 42, offset + len(parts) - len(clean_parts))
        at += 46 + sum(struct.unpack_from("<3H", clean, at + 28))
    return parts + dirty + clean_parts + bytes(clean) + _end(end, len(clean), len(parts))


def _zip64(start=None):
    parts, index, end = _split(ooxml())
    record = struct.pack(
        "<4sQ2H2L4Q", b"PK\x06\x06", 44, 45, 45, 0, 0, 3, 3, len(index),
        len(parts) if start is None else start,
    )  # fmt: skip
    locator = struct.pack("<4sLQL", b"PK\x06\x07", 0, len(parts) + len(index), 1)
    return parts + index + record + locator + end


def _hidden_zip64(count=3):
    """El final de sempre diu el mateix lloc i la seva llargada tapa el registre ZIP64, que
    `zipfile` llegeix sense mirar on diu el localitzador que és."""
    package = _zip64()
    _, index, _ = _split(ooxml())
    start = len(_split(ooxml())[0])
    end = _end(package[-22:], len(index) + 76, start)
    return package[:-22] + end[:8] + struct.pack("<2H", count, count) + end[12:]


def _wrong_count():
    package = ooxml()
    return package[:-14] + struct.pack("<2H", 1, 1) + package[-10:]


def _far_part():
    """L'última part diu que comença al byte 2⁶⁴-1."""
    parts, index, end = _split(ooxml())
    last = index.rindex(b"PK\x01\x02")
    record = bytearray(index[last:] + struct.pack("<2HQ", 1, 8, 2**64 - 1))
    struct.pack_into("<H", record, 30, 12)
    struct.pack_into("<L", record, 42, 0xFFFFFFFF)
    return parts + index[:last] + bytes(record) + _end(end, last + len(record), len(parts))


def test_the_package_with_two_indexes_hides_the_macros_from_zipfile():
    names = zipfile.ZipFile(io.BytesIO(_two_indexes())).namelist()
    assert names == zipfile.ZipFile(io.BytesIO(ooxml())).namelist()


LAYOUTS = [
    _two_indexes(),
    ooxml(extra=[("word/vbaProject.bin", OLE)]) + ooxml(),  # dos ZIP enganxats
    b"PK\x03\x04" + b"\x00" * 40 + ooxml(),
    ooxml() + b"\x00" * 30,
    ooxml()[:-2] + b"\x04\x00nota",  # un comentari al final
    _zip64(),
    _zip64(2**64 - 1),
    _far_part(),
    _hidden_zip64(),
    _hidden_zip64(count=1),
    _wrong_count(),
]


@pytest.mark.parametrize("content", LAYOUTS)
def test_only_one_whole_zip_and_nothing_else_is_accepted(content):
    rejected("memoria.docx", content, "damaged", "està malmès")
    chart = ooxml(PPTX, [("ppt/embeddings/a.docx", content)])
    rejected("xerrada.pptx", chart, "active_content", "un programa o un objecte")


def _named(name, extra=b"", kind=DOCX):
    """Un document amb una part que es diu exactament així (`ZipInfo` en canviaria el nom)."""
    part = zipfile.ZipInfo("a")
    part.filename, part.extra = name, extra
    return ooxml(kind, [(part, "<a/>")])


def _other_name(crc):
    """El camp 0x7075: un segon nom per a la mateixa part, que no tots els programes llegeixen."""
    other = b"word/vbaProject.bin"
    return struct.pack("<2HBL", 0x7075, 5 + len(other), 1, crc) + other


@pytest.mark.parametrize(
    "content",
    [
        _named("word/document2.xml/[0].piece"),
        _named("word/_rels/settings.xml.rels/[0].last.piece"),
        _named("[Content_Types].xml/a"),
        _named("[Content_Types].xml "),
        _named("word/vbaData.xml "),
        _named("word/_rels /a.xml"),
        _named("word\\a.xml"),
        _named("word/a.xml\0.bin"),
        _named("word/a.xml", _other_name(zlib.crc32(b"word/a.xml"))),
    ],
)
def test_names_that_another_program_would_read_differently_are_rejected(content):
    rejected("memoria.docx", content, "damaged", "està malmès")


@pytest.mark.filterwarnings("ignore:Duplicate name")
def test_two_parts_with_the_same_name_are_rejected():
    content = ooxml(extra=[("word/document.xml", "<altra/>")])
    rejected("memoria.docx", content, "damaged", "està malmès")


def test_an_xml_with_a_dtd_is_rejected():
    bomb = '<!DOCTYPE t [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]>'
    content = pack([("[Content_Types].xml", content_types(f"{DOCX}.main+xml", prologue=bomb))])
    rejected("memoria.docx", content, "damaged", "està malmès")


def test_zip_bombs_are_rejected(monkeypatch):
    zeros = ("word/media/image1.bmp", b"\x00" * 5_000_000)  # 5 MB en uns 5 KB
    rejected("memoria.docx", ooxml(extra=[zeros]), "unpacks_too_large", "ocupa massa")
    # Repartida en un document de dins: el pressupost és el mateix.
    nested = [("ppt/embeddings/a.xlsx", ooxml(XLSX, [zeros]))]
    rejected("x.pptx", ooxml(PPTX, nested), "unpacks_too_large", "ocupa massa")
    # El límit total, amb una proporció normal.
    monkeypatch.setattr(office_files, "MAX_UNPACKED_BYTES", 100)
    rejected("memoria.docx", ooxml(), "unpacks_too_large", "ocupa massa")


def test_a_bomb_that_lies_about_its_size_is_rejected():
    """La capçalera diu 10 bytes: no se'n refia ningú, i el CRC no quadra."""
    content = bytearray(pack([("[Content_Types].xml", b"\x00" * 5_000_000)]))
    entry = content.index(b"PK\x01\x02")
    content[entry + 24 : entry + 28] = (10).to_bytes(4, "little")
    rejected("memoria.docx", bytes(content), "damaged", "està malmès")


def test_a_declaration_too_long_is_rejected(monkeypatch):
    monkeypatch.setattr(office_files, "MAX_DECLARATION_BYTES", 70_000)
    noise = "".join(f"<!--{n}-->" for n in range(20_000))
    content = pack([("[Content_Types].xml", content_types(f"{DOCX}.main+xml") + noise)])
    rejected("memoria.docx", content, "unpacks_too_large", "ocupa massa")


def test_a_workbook_with_thousands_of_links_passes_and_the_limit_says_what_it_is(monkeypatch):
    link = (
        '<Relationship Id="rId{0}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/hyperlink" Target="https://cris1954.cat/especie/{0}" TargetMode="External"/>'
    )
    links = "".join(link.format(n) for n in range(6000))
    rels = ("xl/worksheets/_rels/sheet1.xml.rels", f"<Relationships>{links}</Relationships>")
    assert len(rels[1]) > office_files.MAX_DECLARATION_BYTES
    assert validate("dades.xlsx", ooxml(XLSX, [rels])) == XLSX
    monkeypatch.setattr(office_files, "MAX_RELATIONSHIPS_BYTES", 1_000_000)
    book = ooxml(XLSX, [rels])
    chart = ooxml(PPTX, [("ppt/embeddings/a.xlsx", book)], compression=zipfile.ZIP_STORED)
    for name, content in (("dades.xlsx", book), ("x.pptx", chart)):
        rejected(name, content, "too_many_links", "massa enllaços")


def test_a_document_of_an_old_openoffice_says_to_save_it_again():
    old = '<!DOCTYPE m:manifest PUBLIC "-//OpenOffice.org//DTD Manifest 1.0//EN" "Manifest.dtd">'
    content = pack(
        [("mimetype", ODT), ("META-INF/manifest.xml", f'{old}<m:manifest xmlns:m="urn:m"/>')]
    )
    rejected("memoria.odt", content, "old_document", "torna'l a desar")


def test_too_many_parts_are_rejected(monkeypatch):
    monkeypatch.setattr(office_files, "MAX_ENTRIES", 3)
    rejected("memoria.docx", ooxml(extra=[("a.xml", "")]), "too_many_parts", "massa parts")


def test_the_limits_are_shared_with_the_documents_inside(monkeypatch):
    """Molts gràfics, cadascun per sota del topall, no el poden multiplicar."""

    def with_charts(count):
        charts = [(f"ppt/embeddings/{n}.xlsx", ooxml(XLSX)) for n in range(count)]
        return ooxml(PPTX, charts)

    monkeypatch.setattr(office_files, "MAX_DECLARATION_BYTES", 1200)
    assert validate("x.pptx", with_charts(1)) == PPTX
    rejected("x.pptx", with_charts(5), "unpacks_too_large", "ocupa massa")
    monkeypatch.undo()
    monkeypatch.setattr(office_files, "MAX_ENTRIES", 10)
    assert validate("x.pptx", with_charts(1)) == PPTX
    rejected("x.pptx", with_charts(3), "too_many_parts", "massa parts")


def test_a_bank_file_is_not_a_comment_file():
    content = b"11 extracte inventat\n"
    for allowed in (files.ACTIVITY_FILE_TYPES, {"text/plain", "text/csv"}):
        rejected("extracte.n43", content, "type", "no és permès.", allowed=allowed)
    upload = SimpleUploadedFile("extracte.n43", content)
    allowed = files.BANK_STATEMENT_TYPES
    assert files.validate_upload(upload, allowed=allowed, bank_statement=True) == "text/plain"


# --- La còpia que es desa ---------------------------------------------------------------------


def _gap():
    """Bytes entre l'última part i l'índex, que cap índex no anomena."""
    parts, index, end = _split(ooxml())
    hidden = b"word/vbaProject.bin"
    return parts + hidden + index + _end(end, len(index), len(parts) + len(hidden))


@pytest.mark.parametrize(
    ("content", "hidden"),
    [
        (_two_indexes(), b"vbaProject.bin"),
        (_named("word/a.xml", _other_name(0)), b"vbaProject.bin"),
        (_gap(), b"vbaProject.bin"),
        (_hidden_zip64(), b"PK\x06\x06"),
    ],
)
def test_the_copy_only_has_what_was_checked(content, hidden):
    assert hidden in content
    copy = office_files._rebuild(io.BytesIO(content))
    assert hidden not in copy
    assert validate("memoria.docx", copy) == DOCX


def test_the_copy_is_the_same_document():
    from openpyxl import Workbook, load_workbook

    out, book = io.BytesIO(), Workbook()
    book.active.append(["Cala Montgó", 12.5])
    book.save(out)
    copy = office_files.clean_copy(out, out.tell())
    assert [cell.value for cell in load_workbook(io.BytesIO(copy)).active[1]] == [
        "Cala Montgó",
        12.5,
    ]

    def parts(package):
        with zipfile.ZipFile(io.BytesIO(package)) as opened:
            return [(e.filename, e.compress_type, opened.read(e)) for e in opened.infolist()]

    source = {name: rest for name, *rest in parts(out.getvalue())}
    source["docProps/core.xml"][1] = source["docProps/core.xml"][1].replace(b">openpyxl<", b"><")
    assert {name: rest for name, *rest in parts(copy)} == source  # tret de qui l'ha escrit


def test_the_copy_does_not_say_who_wrote_it_and_keeps_the_title():
    from openpyxl import Workbook, load_workbook

    author, out, book = "Autora Inventada", io.BytesIO(), Workbook()
    book.properties.creator = book.properties.lastModifiedBy = author
    book.properties.title = "Cens de prova"
    book.save(out)
    manager = f"<Properties><Company>Club</Company><Manager>{author}</Manager></Properties>"
    word = ooxml(  # el full de dins és el d'un gràfic
        extra=[
            ("docProps/app.xml", manager),
            (
                "package/services/metadata/core-properties/0a1b.psmdcp",
                f"<c:coreProperties><dc:creator>{author}</dc:creator></c:coreProperties>",
            ),
            ("word/embeddings/full.xlsx", out.getvalue()),
        ]
    )
    meta = "".join(
        f"<{tag}>{author}</{tag}>" for tag in ("dc:creator", "meta:initial-creator", "dc:title")
    )
    note = odf(extra=[("meta.xml", f"<m>{meta}</m>".replace(f"{author}</dc:t", "Cens</dc:t"))])

    def everything(package):
        with zipfile.ZipFile(io.BytesIO(package)) as opened:
            parts = [opened.read(name) for name in opened.namelist()]
        return b"".join(everything(p) if p.startswith(b"PK") else p for p in parts)

    for name, content, kind, kept in (
        ("full.xlsx", out.getvalue(), XLSX, b"Cens de prova"),
        ("memoria.docx", word, DOCX, b"<Company>Club<"),
        ("nota.odt", note, ODT, b"<dc:title>Cens<"),
    ):
        copy = office_files.clean_copy(io.BytesIO(content), len(content))
        assert author.encode() in everything(content) and author.encode() not in everything(copy)
        assert kept in everything(copy) and validate(name, copy) == kind
    copy = office_files.clean_copy(out, out.tell())
    assert load_workbook(io.BytesIO(copy)).properties.title == "Cens de prova"


def test_the_copy_of_an_odf_puts_its_type_first_and_uncompressed():
    source = pack(
        [("content.xml", "<c/>"), ("META-INF/manifest.xml", "<manifest/>"), ("mimetype", ODT)]
    )
    copy = office_files.clean_copy(io.BytesIO(source), len(source))
    assert copy[30:].startswith(b"mimetype" + ODT.encode())
    assert validate("memoria.odt", copy) == ODT


def test_the_copy_keeps_the_accents_of_a_name_without_the_utf8_mark():
    source = pack(
        [
            ("mimetype", ODT),
            ("META-INF/manifest.xml", "<manifest/>"),
            ("Pictures/platja_à.png", PNG),
        ]
    )
    unmarked = source.replace(b"\x00\x08\x08\x00", b"\x00\x00\x08\x00")  # sense el bit 11
    assert unmarked != source
    copy = office_files.clean_copy(io.BytesIO(unmarked), len(unmarked))
    with zipfile.ZipFile(io.BytesIO(copy)) as package:
        assert "Pictures/platja_à.png" in package.namelist()


def test_a_declaration_with_a_space_before_is_ambiguous():
    rejected(
        "memoria.docx",
        ooxml(extra=[(" [Content_Types].xml", content_types())]),
        "damaged",
        "està malmès",
    )


def test_the_documents_inside_are_copied_too():
    inner = _named("xl/a.xml", _other_name(0), XLSX)
    source = ooxml(PPTX, [("ppt/embeddings/a.xlsx", inner)], compression=zipfile.ZIP_STORED)
    assert b"vbaProject.bin" in source
    copy = office_files.clean_copy(io.BytesIO(source), len(source))
    assert b"vbaProject.bin" not in copy
    assert validate("xerrada.pptx", copy) == PPTX


def test_nothing_is_copied_without_checking_it():
    content = ooxml(extra=[("word/vbaProject.bin", OLE)])
    with pytest.raises(ValidationError):
        office_files.clean_copy(io.BytesIO(content), len(content))


# --- El tipus de fitxer privat ----------------------------------------------------------------


@pytest.fixture
def photo(personal_account):
    return files.store(
        PNG, owner=personal_account.person, kind=KIND, content_type="image/png",
        download_name="comentari-1.png",
    )  # fmt: skip


@pytest.mark.django_db
def test_what_is_stored_is_always_the_checked_copy(personal_account):
    """Encara que qui el desa se n'oblidi: `store` hi posa la còpia, i res sense comprovar."""

    def store(content):
        return files.store(
            content, owner=personal_account.person, kind=KIND, content_type=DOCX,
            download_name="memoria.docx",
        )  # fmt: skip

    source = ooxml(extra=[("word/", b"")])  # la còpia no porta carpetes
    copy = office_files.clean_copy(io.BytesIO(source), len(source))
    assert store(source).size_bytes == len(copy) != len(source)
    with pytest.raises(ValidationError):
        store(ooxml(extra=[("word/vbaProject.bin", b"x")]))


@pytest.mark.django_db
def test_nobody_opens_it_while_no_module_registers_its_screen(
    photo, personal_account, make_admin, monkeypatch
):
    monkeypatch.setattr(files, "_ACCESS_CHECKS", {})
    assert photo.storage_key.startswith("comentaris/")
    for account in (personal_account, *(make_admin(code) for code in Role.Code.values)):
        assert not files.can_access(account, photo)
        with pytest.raises(Http404):
            files.open_decrypted(account, photo)
    assert not AuditEntry.objects.filter(action="files.opened").exists()


@pytest.mark.django_db
def test_with_a_screen_it_is_always_a_download_and_each_one_is_recorded(
    photo, personal_account, make_admin, monkeypatch
):
    monkeypatch.setattr(files, "_ACCESS_CHECKS", {})
    files.register_access_check(KIND, lambda account, file: True)
    manager = make_admin(Role.Code.COURSES_MANAGER)
    url = reverse("administration:private_file", args=[photo.pk])
    response = admin_client(manager).get(url)
    assert (response.status_code, response.content) == (200, PNG)
    assert response["Content-Disposition"] == 'attachment; filename="comentari-1.png"'
    assert response["X-Content-Type-Options"] == "nosniff"
    entry = AuditEntry.objects.get(target_type="core.privatefile", target_id=str(photo.pk))
    assert (entry.actor_account, entry.details) == (manager, {"kind": KIND})
    assert files.can_access(make_admin(Role.Code.BOARD), photo)  # AC14 «Cons.»
    # Sense cap dels dos permisos, no; tampoc el compte personal de qui l'ha pujat.
    assert not files.can_access(make_admin(Role.Code.SECRETARY), photo)
    assert not files.can_access(personal_account, photo)


@pytest.mark.django_db
def test_who_manages_the_activity_opens_it_only_where_the_screen_says(
    photo, make_admin, monkeypatch
):
    """AC7 val com AC14; de quines activitats, ho decideix la comprovació del mòdul."""
    monkeypatch.setattr(files, "_ACCESS_CHECKS", {})
    without = ["activities.environment.manage"]
    manager = make_admin(Role.Code.COURSES_MANAGER, without=without)
    assert not files.can_access(manager, photo)  # cap pantalla registrada
    mine = [photo]
    files.register_access_check(KIND, lambda account, file: file in mine)
    assert files.can_access(manager, photo)
    mine.clear()
    assert not files.can_access(manager, photo)
    mine.append(photo)
    make_admin(Role.Code.COURSES_MANAGER, without=["activities.manage"])  # al rol sencer
    assert not files.can_access(manager, photo)


# --- L'ajust dels formats actius (VC-87, AJ02-33) ---------------------------------------------

SETTING = "activities.comment_file_types"


@pytest.mark.django_db
def test_the_setting_starts_with_every_format_and_only_the_administrator_edits_it(make_admin):
    setting = Setting.objects.get(key=SETTING)
    codes = business_settings.get(SETTING)
    assert codes == [code for code, _label in setting.choices]
    assert files.types_of(codes) == files.ACTIVITY_FILE_TYPES
    assert not any("/" in label for _code, label in setting.choices)  # noms, no tipus MIME
    editors = [r for r in Role.Code.values if business_settings.can_edit(make_admin(r), setting)]
    assert editors == [Role.Code.ADMINISTRATOR]


@pytest.mark.django_db
def test_the_administrator_ticks_the_active_formats(make_admin):
    admin = make_admin(Role.Code.ADMINISTRATOR)
    client = admin_client(admin)
    url = reverse("administration:setting_detail", args=["activities", SETTING])
    html = client.get(url).content.decode()
    assert html.count('type="checkbox"') == html.count(" checked") == 12
    assert "Word (.docx)" in html and "vnd." not in html
    assert "una opció o més de la llista" in html
    for wrong in ([], ["exe"], ["heic"]):
        assert client.post(url, {"value": wrong}).status_code == 200
    assert len(business_settings.get(SETTING)) == 12  # no s'ha desat res
    assert client.post(url, {"value": ["pdf", "docx"]}).status_code == 302
    allowed = files.types_of(business_settings.get(SETTING))
    assert validate("memoria.docx", ooxml(), allowed=allowed) == DOCX
    rejected("dades.xlsx", ooxml(XLSX), "type", "no és permès", allowed=allowed)
    assert "PDF (.pdf), Word (.docx)" in client.get(url).content.decode()


@pytest.mark.django_db
def test_the_migration_of_the_setting_can_be_undone():
    migration = import_module("apps.core.migrations.0144_comment_file_types")
    cells = RolePermission.objects.filter(permission_code=migration.CODE)
    migration.unload(django_apps, None)
    assert not Setting.objects.filter(key=SETTING).exists() and not cells.exists()
    migration.load(django_apps, None)
    migration.load(django_apps, None)
    assert Setting.objects.filter(key=SETTING).count() == cells.count() == 1


@pytest.mark.django_db
def test_it_belongs_to_the_club_and_stays_after_an_erasure(photo, personal_account):
    """L'autor passa a la referència (ENC-146, criteri 7): el fitxer no s'esborra amb la persona."""
    assert files.expire_owner_files(personal_account.person) == 0
    photo.refresh_from_db()
    assert photo.expires_at is None
