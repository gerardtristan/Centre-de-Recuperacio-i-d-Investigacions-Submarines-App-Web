"""Documents de Word, PowerPoint, Excel i LibreOffice que algú puja (ENC-146, decisió 134).

Són paquets ZIP. `package_type` els obre en memòria, sense desar res al disc, i en torna el tipus
real segons el que declara el mateix paquet; no se'n refia del nom ni de les mides de la capçalera.
Rebutja les macros, els executables o binaris incrustats, els paquets xifrats o malmesos, un ZIP
qualsevol, els que en desfer-se passen dels límits i, en un document d'Office, les plantilles, els
objectes i els documents que es carreguen de fora del fitxer.

Un gràfic d'un document és un altre document a dins (`embeddings/*.xlsx`): es comprova igual, amb el
mateix pressupost, i no en pot portar cap més.

El que es desa és la còpia de `clean_copy`, mai l'original: només porta les parts mirades. Per això
no cal comparar les capçaleres locals amb l'índex ni buscar res als forats entre les parts: a la
còpia no hi arriben, i cap programa no hi pot llegir una cosa que aquí no s'hagi vist.

No és un antivirus. No mira el text: un camp `DDEAUTO` del Word o una fórmula DDE de l'Excel hi
passen (el programa pregunta abans d'executar-los), ni un fragment HTML o RTF inserit (`altChunk`).
Tampoc un objecte de LibreOffice enllaçat a fora (`xlink:href` al `content.xml`): el programa
pregunta abans d'actualitzar-lo, i llegir un full de càlcul gran ocuparia el servidor molts segons.
Ni una imatge enllaçada a fora, una fórmula cap a un altre llibre o l'origen d'una combinació de
correspondència: no hi entren macros, però en obrir el document el servidor de fora ho pot saber.
"""

import io
import re
import struct
import zipfile
import zlib

from defusedxml.common import DTDForbidden
from defusedxml.ElementTree import ParseError, fromstring
from django.core.exceptions import ValidationError
from django.utils.translation import gettext

_OOXML = "application/vnd.openxmlformats-officedocument."
_ODF = "application/vnd.oasis.opendocument."
EXTENSIONS = {
    f"{_OOXML}wordprocessingml.document": {".docx"},
    f"{_OOXML}presentationml.presentation": {".pptx"},
    f"{_OOXML}spreadsheetml.sheet": {".xlsx"},
    f"{_ODF}text": {".odt"},
    f"{_ODF}presentation": {".odp"},
    f"{_ODF}spreadsheet": {".ods"},
}
TYPES = frozenset(EXTENSIONS)

ZIP_MAGIC = b"PK\x03\x04"
# Contenidor binari antic de Microsoft: un .doc, un document amb contrasenya, un objecte OLE o el
# projecte de macros, encara que li hagin canviat el nom.
OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_EXECUTABLE_MAGIC = (OLE_MAGIC, b"MZ", b"\x7fELF")

# Límits de seguretat (codi, no ajust): protegeixen el servidor d'un paquet petit que en desfer-se
# n'ocupa molt («bomba ZIP»). Un document normal de 10 MB, el màxim d'una pujada, hi cap.
# Tots, menys el dels documents de dins, es comparteixen entre el document i els que porta a dins.
MAX_ENTRIES = 5000  # una presentació de 200 diapositives en té unes 1.500
MAX_UNPACKED_BYTES = 100 * 1024 * 1024
MAX_RATIO = 100  # un full de càlcul molt repetitiu arriba a unes 30 vegades
MAX_NESTED_BYTES = 10 * 1024 * 1024  # un document de dins, l'única part gran que es té en memòria
# Els XML que es llegeixen sencers: el cost és el nombre de nodes. En una presentació de 300
# diapositives, uns 400 KB entre tots.
MAX_DECLARATION_BYTES = 1024 * 1024
# Els enllaços, a part: 5.000 en un full de càlcul en són 1 MB (uns 0,3 s de lectura).
MAX_RELATIONSHIPS_BYTES = 4 * 1024 * 1024
_CHUNK = 64 * 1024

# Les propietats del document (Office i LibreOffice) i, d'elles, les que diuen qui l'ha fet. El
# títol i la resta es queden: una portada del Word els ensenya.
_PROPERTIES = ("docprops/core.xml", "docprops/app.xml", ".psmdcp", "meta.xml")
_AUTHOR = re.compile(
    rb"(<(?:[\w.-]+:)?(?:creator|lastModifiedBy|Manager|initial-creator|printed-by)"
    rb"(?:\s[^<>]*)?>)[^<]+(?=</)"
)

_CONTENT_TYPES = "[content_types].xml"
_MIMETYPE = "mimetype"
_MANIFEST = "meta-inf/manifest.xml"
_DECLARATIONS = {_CONTENT_TYPES, _MIMETYPE, _MANIFEST}
_RELATIONSHIPS = ".rels"  # a què enllaça cada part, dins o fora del paquet
# Els índexs de les biblioteques Basic: LibreOffice els pot desar encara que no hi hagi cap macro.
_LIBRARY_INDEXES = {"script-lc.xml", "script-lb.xml"}
# Una plantilla en aquest mateix ordinador, com la desa el Word: «file:///C:\…», «C:\…» o, al Mac,
# «file:///Users/…». Res que pugui acabar en un servidor: «\\», escrit o codificat, ni «??» ni «..».
_LOCAL_PATH = re.compile(
    r"(?!.*(\\\\|%5c|\?\?|\.\.))((file:///)?[a-z]:[\\/]|file:///Users/)", re.IGNORECASE | re.DOTALL
)
# El que el Word o l'Excel van a buscar fora en obrir el document.
_LOADED_KINDS = (
    "/oleobject", "/frame", "/subdocument", "/afchunk", "/package", "/control", "/vbaproject"
)  # fmt: skip

# El que aixequen `zipfile` i `defusedxml` (una DTD és un `ValueError`) amb un paquet malmès o fet
# expressament per fer-los fallar.
_BROKEN = (
    zipfile.BadZipFile, zlib.error, struct.error, EOFError, LookupError, OSError, OverflowError,
    ParseError, RuntimeError, ValueError,
)  # fmt: skip


def _error(code: str) -> ValidationError:
    messages = {
        "macros": gettext(
            "Aquest document porta macros (petits programes) i no es pot adjuntar. Desa'l sense "
            "macros, com a .docx, .pptx, .xlsx, .odt, .odp o .ods, o com a PDF, i torna'l a pujar."
        ),
        "active_content": gettext(
            "Aquest document porta a dins un programa o un objecte incrustat que no es pot "
            "comprovar. Treu-lo, o desa el document com a PDF, i torna'l a pujar."
        ),
        "external": gettext(
            "Aquest document carrega una plantilla o un objecte que és fora del fitxer, i per aquí "
            "hi podrien entrar macros. Copia'n el contingut en un document nou, o desa'l com a "
            "PDF, i torna'l a pujar."
        ),
        "protected": gettext(
            "Aquest document té contrasenya o és d'un format antic (.doc, .ppt, .xls). Desa'l "
            "sense contrasenya com a .docx, .pptx o .xlsx i torna'l a pujar."
        ),
        "other_format": gettext(
            "Aquest document és d'un format que no es pot adjuntar. Desa'l com a .docx, .pptx, "
            ".xlsx, .odt, .odp o .ods, o com a PDF, i torna'l a pujar."
        ),
        "not_document": gettext(
            "Aquest fitxer és un paquet comprimit (ZIP), no un document de Word, PowerPoint, Excel "
            "o LibreOffice. Descomprimeix-lo i adjunta els documents d'un en un."
        ),
        "damaged": gettext(
            "Aquest document està malmès i no es pot comprovar. Obre'l amb el programa amb què el "
            "vas fer, torna'l a desar i puja'l un altre cop."
        ),
        "too_many_parts": gettext(
            "Aquest document té massa parts a dins per poder-lo comprovar. Divideix-lo en dos, o "
            "desa'l com a PDF, i torna'l a pujar."
        ),
        "too_many_links": gettext(
            "Aquest document té massa enllaços per poder-los comprovar. Divideix-lo en dos, o "
            "desa'l com a PDF, i torna'l a pujar."
        ),
        "old_document": gettext(
            "Aquest document és d'una versió antiga d'OpenOffice o LibreOffice i no es pot "
            "comprovar. Obre'l amb una versió actual, torna'l a desar i puja'l un altre cop."
        ),
        "unpacks_too_large": gettext(
            "Aquest document ocupa massa quan s'obre. Fes-ne les imatges més petites, divideix-lo "
            "o desa'l com a PDF, i torna'l a pujar."
        ),
    }
    return ValidationError(messages[code], code=code)


class _Budget:
    """El que encara es pot llegir, un de sol per al document i els de dins."""

    def __init__(self, size: int):
        self.left = {
            "unpacks_too_large": min(MAX_UNPACKED_BYTES, size * MAX_RATIO),
            "too_many_parts": MAX_ENTRIES,
            "too_much_xml": MAX_DECLARATION_BYTES,
            "too_many_links": MAX_RELATIONSHIPS_BYTES,
        }

    def spend(self, limit: str, count: int) -> None:
        self.left[limit] -= count
        if self.left[limit] < 0:
            raise _error("unpacks_too_large" if limit == "too_much_xml" else limit)


def check_not_old_or_protected(head: bytes) -> None:
    if head.startswith(OLE_MAGIC):
        raise _error("protected")


def package_type(source, size: int) -> str:
    """El tipus (de `TYPES`) del paquet ZIP de `source`, de `size` bytes, o `ValidationError`."""
    return _package_type(source, size, _Budget(size))


def clean_copy(source, size: int) -> bytes:
    """El mateix document, refet només amb les parts que s'han mirat i sense l'autor a les
    propietats: és el que s'ha de desar. Torna a passar la comprovació (`ValidationError`), i amb
    ella els límits: mai no copia res sense mirar. El nom de qui ha fet un comentari o un canvi
    marcat a dins del document s'hi queda.
    """
    package_type(source, size)
    return _rebuild(source)


def _open(source) -> zipfile.ZipFile:
    """Un nom sense la marca d'UTF-8 es llegeix com a UTF-8: si no, a la còpia sortiria canviat."""
    return zipfile.ZipFile(source, metadata_encoding="utf-8")


def _rebuild(source) -> bytes:
    """Mateix ordre, noms i compressió; sense camps extra, dates, comentaris, carpetes ni forats. El
    `mimetype` d'un ODF va primer i sense comprimir, com demana el format. Amb el nivell de
    compressió 1: un document fet expressament trigava uns 10 s amb el d'inici, i ara 1."""
    out = io.BytesIO()
    with _open(source) as package, zipfile.ZipFile(out, "w", compresslevel=1) as copy:
        for entry in sorted(_entries(package), key=lambda entry: entry.filename != _MIMETYPE):
            stored = entry.filename == _MIMETYPE
            copy.compression = zipfile.ZIP_STORED if stored else entry.compress_type
            with package.open(entry) as content, copy.open(entry.filename, "w") as target:
                chunk = content.read(_CHUNK)
                if chunk.startswith(ZIP_MAGIC):  # un document de dins
                    chunk = _rebuild(io.BytesIO(chunk + content.read()))
                elif entry.filename.lstrip("/").lower().endswith(_PROPERTIES):
                    # shortcut: només els primers 64 KB; unes propietats de debò en són 1 o 2
                    chunk = _AUTHOR.sub(rb"\1", chunk)
                while chunk:
                    target.write(chunk)
                    chunk = content.read(_CHUNK)
    return out.getvalue()


def _package_type(source, size, budget, *, nested=False) -> str:
    try:
        with _open(source) as package:
            _check_layout(source, size, package)
            return _inspect(package, budget, nested=nested)
    except _BROKEN:
        raise _error("damaged") from None


def _check_layout(source, size, package) -> None:
    """Un sol ZIP, sencer i sense res més: tots els programes hi han de llegir el mateix índex.

    `zipfile` el busca «mida» bytes abans del final i no fa cas de la posició escrita; d'altres hi
    van directament, i hi podrien trobar un altre índex, amb macros. Per això han de coincidir, el
    final són els últims 22 bytes (cap comentari), els comptadors diuen les parts que hi ha i la
    primera és al byte 0. Un ZIP64 es coneix pel localitzador, just abans del final: `zipfile` el
    llegeix sempre, encara que el final no l'anunciï, i d'altres no; per això no n'entra cap.
    """
    source.seek(size - 42)
    locator, signature, *counts, length, start, comment = struct.unpack(
        "<4s16x4s4H2LH", source.read(42)
    )
    entries = package.infolist()
    first = min((entry.header_offset for entry in entries), default=-1)
    if (
        locator == b"PK\x06\x07"
        or signature != b"PK\x05\x06"
        or counts != [0, 0, len(entries), len(entries)]
        or comment
        or start != package.start_dir
        or start + length != size - 22
        or first != 0
    ):
        raise _error("damaged")


def _is_ambiguous(entry) -> bool:
    """Un nom que un altre programa podria llegir diferent: amb un segon nom al camp extra o un NUL
    (`zipfile` el canvia), amb «\\», amb espais als extrems, un tros d'una part (`.piece`) o una
    declaració de tipus que no es diu exactament així."""
    name = entry.orig_filename.lower()
    return (
        entry.filename != entry.orig_filename
        or "\\" in name
        or any(folder != folder.strip() for folder in name.split("/"))
        or ".piece" in name
        or (name.startswith(_CONTENT_TYPES) and name != _CONTENT_TYPES)
    )


def _is_macro(name: str) -> bool:
    *folders, file = name.split("/")
    return (
        "vbaproject" in name
        or "scripts" in folders
        or ("basic" in folders and file not in _LIBRARY_INDEXES)
    )


def _entries(package) -> list:
    """Les parts, sense les carpetes. Una carpeta amb contingut l'amagaria: es queda a la llista i
    `_inspect` la rebutja."""
    return [
        entry
        for entry in package.infolist()
        if not entry.is_dir() or entry.file_size or entry.compress_size > 2  # 2: «deflate» de res
    ]


def _inspect(package, budget, *, nested) -> str:
    budget.spend("too_many_parts", len(package.infolist()))
    entries = _entries(package)
    parts = {entry.filename.lstrip("/").lower(): entry for entry in entries}
    if any(entry.flag_bits & 0x1 for entry in entries):
        raise _error("protected")
    # Un nom repetit deixaria que Word en llegís una part i nosaltres una altra. I, fora de
    # «deflate», `zipfile` desfà cada bloc sense cap topall.
    if len(parts) != len(entries) or any(
        entry.is_dir()
        or _is_ambiguous(entry)
        or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
        for entry in entries
    ):
        raise _error("damaged")
    if (_CONTENT_TYPES in parts) == (_MIMETYPE in parts):  # cap dels dos formats, o tots dos
        raise _error("not_document")
    if any(_is_macro(name) for name in parts):
        raise _error("macros")
    if any("activex" in name for name in parts):
        raise _error("active_content")

    declared = {}
    for name, entry in parts.items():
        content = _read_part(package, entry, name, budget)
        if name in _DECLARATIONS:
            declared[name] = content
        elif _is_relationships(name):
            _check_relationships(content)
        elif _is_library_index(name):
            _check_library(content)
        elif content.startswith(ZIP_MAGIC):
            if nested:
                raise _error("active_content")
            _check_nested(content, budget)
        elif content.startswith(_EXECUTABLE_MAGIC) or "embeddings/" in name:
            raise _error("active_content")
    return _ooxml_type(declared) if _CONTENT_TYPES in declared else _odf_type(declared)


def _is_relationships(name: str) -> bool:
    return name.endswith(_RELATIONSHIPS) or "_rels" in name.split("/")[:-1]


def _is_library_index(name: str) -> bool:
    *folders, file = name.split("/")
    return "basic" in folders and file in _LIBRARY_INDEXES


def _check_nested(content: bytes, budget) -> None:
    """El document de dins. El que en falla es diu del de fora, que és el que la persona té: les
    macros i els límits, tal com són; la resta, com un objecte que no es pot comprovar."""
    try:
        _package_type(io.BytesIO(content), len(content), budget, nested=True)
    except ValidationError as error:
        if error.code in {
            "macros", "external", "too_many_parts", "too_many_links", "unpacks_too_large",
        }:  # fmt: skip
            raise
        raise _error("active_content") from None


def _read_part(package, entry, name, budget) -> bytes:
    """Llegeix la part sencera, a trossos i amb topall (`zipfile` en comprova el CRC en acabar), i
    en torna el començament; sencera, només si és un XML que es mira o un document de dins."""
    xml_limit = None
    if _is_relationships(name):
        xml_limit = "too_many_links"
    elif name in _DECLARATIONS or _is_library_index(name):
        xml_limit = "too_much_xml"
    kept = []
    with package.open(entry) as part:
        while chunk := part.read(_CHUNK):
            budget.spend("unpacks_too_large", len(chunk))
            if xml_limit:
                budget.spend(xml_limit, len(chunk))
            if not kept or xml_limit or kept[0].startswith(ZIP_MAGIC):
                kept.append(chunk)
            if len(kept) * _CHUNK > MAX_NESTED_BYTES:
                raise _error("unpacks_too_large")
    return b"".join(kept)


def _check_relationships(content: bytes) -> None:
    """El Word baixa sol la plantilla, l'objecte o el document de fora en obrir-se. Un enllaç
    normal hi va, i també una plantilla de l'ordinador de qui l'ha escrit."""
    for node in fromstring(content, forbid_dtd=True):
        kind, mode = node.get("Type", "").strip().lower(), node.get("TargetMode", "").strip()
        if mode.lower() != "external":
            continue
        local = _LOCAL_PATH.match(node.get("Target", "").strip())
        if kind.endswith(_LOADED_KINDS) or (kind.endswith("/attachedtemplate") and not local):
            raise _error("external")


def _check_library(content: bytes) -> None:
    """L'índex d'una biblioteca Basic buida hi va; si anomena un mòdul o n'enllaça una altra, no.
    LibreOffice hi escriu un DOCTYPE: s'admet, però cap entitat (`defusedxml`)."""
    for node in fromstring(content).iter():
        names = {name.rpartition("}")[2] for name in node.keys()}
        if node.tag.rpartition("}")[2] == "element" or "href" in names:
            raise _error("macros")


def _ooxml_type(declared) -> str:
    root = fromstring(declared[_CONTENT_TYPES], forbid_dtd=True)
    types = {node.get("ContentType", "").strip().lower() for node in root}
    # Un .xlsb diu «binary.macroEnabled» encara que no en porti cap: és un altre format.
    if any("vbaproject" in t or ("macro" in t and ".binary." not in t) for t in types):
        raise _error("macros")
    if any("activex" in value for value in types):
        raise _error("active_content")
    found = [kind for kind in TYPES if f"{kind}.main+xml" in types]
    if len(found) != 1:
        raise _error("other_format")
    return found[0]


def _odf_type(declared) -> str:
    kind = declared[_MIMETYPE].decode("ascii").strip()
    if kind not in TYPES or not kind.startswith(_ODF):
        raise _error("other_format" if kind.startswith(_ODF) else "not_document")
    if _MANIFEST not in declared:
        raise _error("damaged")
    try:
        manifest = fromstring(declared[_MANIFEST], forbid_dtd=True)
    except DTDForbidden:  # el manifest dels OpenOffice antics en porta un
        raise _error("old_document") from None
    if any(node.tag.endswith("}encryption-data") for node in manifest.iter()):
        raise _error("protected")
    return kind
