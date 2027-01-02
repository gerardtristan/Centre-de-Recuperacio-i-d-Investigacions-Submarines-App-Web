"""Els documents del conjunt «any»: fitxers petits, sense res a dins que es pugui executar i amb
«Document de prova» ben visible. El text és a la taula 18 de la guia.

    demo_documents.upload("factura-vaixell")   # a punt per a qualsevol servei de pujada
    demo_documents.pdf(titol, linies)          # bytes; també docx(), xlsx() i csv()

El mateix text dona sempre els mateixos bytes: res de dates ni de compressió. Els paquets d'Office
es fan a mà perquè `openpyxl` hi escriu l'hora.
"""

import csv as csv_format
import io
import textwrap
import zipfile
from functools import cache
from xml.sax.saxutils import escape

from django.core.files.uploadedfile import SimpleUploadedFile

from . import demo_year

NOTICE = "Document de prova"
FOOTER = "Dades inventades per a la demostració. Sense cap valor."
_OOXML = "application/vnd.openxmlformats-officedocument."
_SCHEMAS = "http://schemas.openxmlformats.org"
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


# --- PDF ---------------------------------------------------------------------------------------


def _pdf_text(x: int, y: int, size: int, words: str, font="F1", color="0.07 0.13 0.18") -> bytes:
    raw = words.encode("cp1252", "replace")
    raw = raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return f"BT {color} rg /{font} {size} Tf {x} {y} Td (".encode() + raw + b") Tj ET\n"


def pdf(title: str, lines) -> bytes:
    """Un full A4: l'avís a dalt, el títol i cada línia en un paràgraf."""
    page = b"0.004 0.38 0.294 rg 0 782 595 60 re f\n"
    page += _pdf_text(56, 804, 20, NOTICE, "F2", "1 1 1")
    y = 738
    for part in textwrap.wrap(title, 44):
        page += _pdf_text(56, y, 20, part, "F2")
        y -= 26
    y -= 14
    for line in lines:
        for part in textwrap.wrap(line, 82):
            page += _pdf_text(56, y, 12, part)
            y -= 18
        y -= 10
    page += _pdf_text(56, 44, 9, FOOTER, color="0.35 0.42 0.46")
    font = b"<< /Type /Font /Subtype /Type1 /BaseFont /%s /Encoding /WinAnsiEncoding >>"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(page), page),
        font % b"Helvetica",
        font % b"Helvetica-Bold",
    ]
    content, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(content))
        content += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    table = b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    return content + (
        b"xref\n0 %d\n0000000000 65535 f \n%strailer\n<< /Size %d /Root 1 0 R >>\n"
        b"startxref\n%d\n%%%%EOF\n" % (len(objects) + 1, table, len(objects) + 1, len(content))
    )


# --- Word i Excel --------------------------------------------------------------------------------


def _package(kind: str, main: str, parts: dict[str, str]) -> bytes:
    """Un paquet d'Office amb el document principal a `main` (`kind`: el seu tipus)."""
    overrides = "".join(
        f'<Override PartName="/{name}" ContentType="application/vnd.'
        f'openxmlformats-officedocument.{part_kind}+xml"/>'
        for name, part_kind in (
            (main, f"{kind}.main"),
            ("xl/worksheets/sheet1.xml", "spreadsheetml.worksheet"),
        )
        if name in parts
    )
    relation = f'<Relationship Id="rId1" Type="{_SCHEMAS}/officeDocument/2006/relationships/'
    relations = f'<Relationships xmlns="{_SCHEMAS}/package/2006/relationships">'
    files = {
        "[Content_Types].xml": f'<Types xmlns="{_SCHEMAS}/package/2006/content-types">'
        '<Default Extension="rels" '
        'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        f'<Default Extension="xml" ContentType="application/xml"/>{overrides}</Types>',
        "_rels/.rels": f'{relations}{relation}officeDocument" Target="{main}"/></Relationships>',
        **parts,
    }
    if "xl/worksheets/sheet1.xml" in parts:
        files["xl/_rels/workbook.xml.rels"] = (
            f'{relations}{relation}worksheet" Target="worksheets/sheet1.xml"/></Relationships>'
        )
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as package:
        for name, content in files.items():
            package.writestr(zipfile.ZipInfo(name), _HEAD + content)  # sense data: la del 1980
    return out.getvalue()


def docx(title: str, lines) -> bytes:
    def paragraph(words, size, bold="", color="11212D"):
        return (
            f'<w:p><w:pPr><w:spacing w:after="160"/></w:pPr><w:r><w:rPr>{bold}'
            f'<w:color w:val="{color}"/><w:sz w:val="{size}"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(words)}</w:t></w:r></w:p>'
        )

    body = paragraph(NOTICE, 28, "<w:b/>", "01614B") + paragraph(title, 36, "<w:b/>")
    body += "".join(paragraph(line, 22) for line in lines) + paragraph(FOOTER, 16, color="5B6C75")
    return _package(
        "wordprocessingml.document",
        "word/document.xml",
        {
            "word/document.xml": f'<w:document xmlns:w="{_SCHEMAS}/wordprocessingml/2006/main">'
            f"<w:body>{body}</w:body></w:document>"
        },
    )


def _rows(title: str, lines) -> list[list[str]]:
    """Cada línia és una fila; les cel·les se separen amb «;»."""
    table = [[cell.strip() for cell in line.split(";")] for line in lines]
    return [[NOTICE], [title], [], *table, [], [FOOTER]]


def xlsx(title: str, lines) -> bytes:
    def cell(row, column, value):
        where = f'r="{chr(65 + column)}{row}"'
        number = value.replace(",", ".", 1)
        if number.replace(".", "", 1).isdigit():
            return f"<c {where}><v>{number}</v></c>"
        return f'<c {where} t="inlineStr"><is><t>{escape(value)}</t></is></c>'

    data = "".join(
        f'<row r="{n}">{"".join(cell(n, i, value) for i, value in enumerate(row))}</row>'
        for n, row in enumerate(_rows(title, lines), start=1)
    )
    main = f'xmlns="{_SCHEMAS}/spreadsheetml/2006/main"'
    return _package(
        "spreadsheetml.sheet",
        "xl/workbook.xml",
        {
            "xl/workbook.xml": f"<workbook {main} "
            f'xmlns:r="{_SCHEMAS}/officeDocument/2006/relationships"><sheets>'
            '<sheet name="Full 1" sheetId="1" r:id="rId1"/></sheets></workbook>',
            "xl/worksheets/sheet1.xml": f"<worksheet {main}>"
            '<cols><col min="1" max="1" width="34" customWidth="1"/>'
            '<col min="2" max="8" width="16" customWidth="1"/></cols>'
            f"<sheetData>{data}</sheetData></worksheet>",
        },
    )


def csv(title: str, lines) -> bytes:
    """Amb la marca d'UTF-8 i «;», com els exporta l'app: l'Excel l'obre bé."""
    out = io.StringIO()
    csv_format.writer(out, delimiter=";", lineterminator="\r\n").writerows(_rows(title, lines))
    return out.getvalue().encode("utf-8-sig")


# --- La taula 18 ------------------------------------------------------------------------------

FORMATS = {
    "PDF": (pdf, "application/pdf"),
    "DOCX": (docx, f"{_OOXML}wordprocessingml.document"),
    "XLSX": (xlsx, f"{_OOXML}spreadsheetml.sheet"),
    "CSV": (csv, "text/csv"),
}


@cache
def catalogue() -> dict[str, dict[str, str]]:
    """Cada fila de la taula 18, pel nom del document."""
    return {row["Document"]: row for row in demo_year.table("18")}


def matching(text: str) -> list[str]:
    """Els noms dels que serveixen per a `text` («Ajut», «Factura», «Reglament»…)."""
    wanted = text.strip().casefold()
    return [
        name
        for name, row in catalogue().items()
        if wanted in {part.strip().casefold() for part in row["Serveix per a"].split(";")}
    ]


@cache
def content(name: str) -> bytes:
    row = catalogue()[name]
    make, _type = FORMATS[row["Format"]]
    return make(row["Títol"], [line.strip() for line in row["Contingut"].split(" / ")])


def upload(name: str) -> SimpleUploadedFile:
    kind = catalogue()[name]["Format"]
    return SimpleUploadedFile(
        f"{name}.{kind.lower()}", content(name), content_type=FORMATS[kind][1]
    )
