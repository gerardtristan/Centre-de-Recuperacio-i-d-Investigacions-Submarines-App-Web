"""ENC-146, part del nucli: els documents de Word, PowerPoint, Excel i LibreOffice que es poden
adjuntar a un comentari, i el tipus de fitxer privat que els guarda. Els paquets es construeixen
aquí mateix, amb dades inventades: cap binari al repositori."""

import io
import zipfile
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
        (
            "x.pptx",
            ooxml(PPTX, [("ppt/embeddings/a.xlsx", ooxml(XLSX, [("vbaProject.bin", OLE)]))]),
        ),
    ],
)
def test_macros_are_rejected(name, content):
    rejected(name, content, "macros", "porta macros")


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
        pack([("[Content_Types].xml", content_types("text/xml"))]),
        pack([("mimetype", "application/epub+zip")]),
        ooxml(extra=[("mimetype", ODT)]),  # dos formats alhora: cada programa en llegiria un
        ooxml(types=[f"{XLSX}.main+xml"]),
    ],
)
def test_any_other_zip_is_rejected(name, content):
    rejected(name, content, "not_document", "un paquet comprimit (ZIP)")


@pytest.mark.parametrize("name", ["memoria.docx", "dades.xlsx", "memoria.odt", "foto.png"])
def test_a_program_with_the_name_of_a_document_is_rejected(name):
    rejected(name, EXE, "type", "no és el que diu el nom")


def test_a_heic_photo_is_rejected_and_asks_for_a_jpg():
    """P-1304 A: res no en sap treure la ubicació. On ja s'admetia, com sempre."""
    heic = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 8
    rejected("foto.heic", heic, "type", "Desa-la com a JPG")
    assert validate("foto.heic", heic, allowed=files.UPLOAD_TYPES) == "image/heic"


def _linked(kind, target, mode="External"):
    office = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rels = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{office}/{kind}" Target="{target}" TargetMode="{mode}"/>'
        "</Relationships>"
    )
    return ooxml(extra=[("word/_rels/settings.xml.rels", rels)])


@pytest.mark.parametrize(
    "target", ["https://exemple.invalid/p.dotm", "file://servidor/p.dotm", "file:///C:/p.dotx"]
)
def test_a_template_outside_the_file_is_rejected(target):
    document = _linked("attachedTemplate", target)
    rejected("memoria.docx", document, "remote_template", "una plantilla que és fora del fitxer")
    chart = ooxml(PPTX, [("ppt/embeddings/a.docx", document)])
    rejected("x.pptx", chart, "remote_template", "una plantilla que és fora del fitxer")


def test_a_normal_link_passes():
    assert validate("memoria.docx", _linked("hyperlink", "https://cris1954.cat/")) == DOCX
    assert validate("memoria.docx", _linked("image", "media/image1.png", "Internal")) == DOCX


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
    ],
)
def test_damaged_packages_are_rejected(name, content):
    rejected(name, content, "damaged", "està malmès")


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


def test_too_many_parts_are_rejected(monkeypatch):
    monkeypatch.setattr(office_files, "MAX_ENTRIES", 3)
    rejected("memoria.docx", ooxml(extra=[("a.xml", "")]), "too_many_parts", "massa parts")


# --- El tipus de fitxer privat ----------------------------------------------------------------


@pytest.fixture
def photo(personal_account):
    return files.store(
        PNG, owner=personal_account.person, kind=KIND, content_type="image/png",
        download_name="comentari-1.png",
    )  # fmt: skip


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
