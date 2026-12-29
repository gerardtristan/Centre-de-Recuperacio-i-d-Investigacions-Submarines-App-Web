"""Documents de Word, PowerPoint, Excel i LibreOffice que algú puja (ENC-146, decisió 134).

Són paquets ZIP. `package_type` els obre en memòria, sense desar res al disc, i en torna el tipus
real segons el que declara el mateix paquet; no se'n refia del nom ni de les mides de la capçalera.
Rebutja les macros, les plantilles de fora del fitxer (en poden portar), els objectes executables o
binaris incrustats, els paquets xifrats o malmesos, un ZIP qualsevol i els que en desfer-se passen
dels límits. No és un antivirus.

Un gràfic d'un document és un altre document a dins (`embeddings/*.xlsx`): es comprova igual, amb el
mateix pressupost, i no en pot portar cap més.
"""

import io
import struct
import zipfile
import zlib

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
MAX_ENTRIES = 5000  # una presentació de 200 diapositives en té unes 1.500
MAX_UNPACKED_BYTES = 100 * 1024 * 1024
MAX_RATIO = 100  # un full de càlcul molt repetitiu arriba a unes 30 vegades
MAX_NESTED_BYTES = 10 * 1024 * 1024  # un document de dins, l'única part gran que es té en memòria
MAX_DECLARATION_BYTES = 2 * 1024 * 1024
_CHUNK = 64 * 1024

_CONTENT_TYPES = "[content_types].xml"
_MIMETYPE = "mimetype"
_MANIFEST = "meta-inf/manifest.xml"
_DECLARATIONS = {_CONTENT_TYPES, _MIMETYPE, _MANIFEST}
_RELATIONSHIPS = ".rels"  # a què enllaça cada part, dins o fora del paquet

# El que aixequen `zipfile` i `defusedxml` (una DTD és un `ValueError`) amb un paquet malmès o fet
# expressament per fer-los fallar.
_BROKEN = (
    zipfile.BadZipFile, zlib.error, struct.error, EOFError, OSError, RuntimeError, ValueError,
    ParseError,
)  # fmt: skip


def _error(code: str) -> ValidationError:
    messages = {
        "macros": gettext(
            "Aquest document porta macros (petits programes) i no es pot adjuntar. Desa'l sense "
            "macros, com a .docx, .pptx, .xlsx, .odt, .odp o .ods, i torna'l a pujar."
        ),
        "remote_template": gettext(
            "Aquest document es basa en una plantilla que és fora del fitxer, i per aquí hi "
            "podrien entrar macros. Copia'n el contingut en un document nou, o desa'l com a PDF, i "
            "torna'l a pujar."
        ),
        "active_content": gettext(
            "Aquest document porta a dins un programa o un objecte incrustat que no es pot "
            "comprovar. Treu-lo, o desa el document com a PDF, i torna'l a pujar."
        ),
        "protected": gettext(
            "Aquest document té contrasenya o és d'un format antic (.doc, .ppt, .xls). Desa'l "
            "sense contrasenya com a .docx, .pptx o .xlsx i torna'l a pujar."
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
        "unpacks_too_large": gettext(
            "Aquest document ocupa massa quan s'obre. Fes-ne les imatges més petites, divideix-lo "
            "o desa'l com a PDF, i torna'l a pujar."
        ),
    }
    return ValidationError(messages[code], code=code)


class _Budget:
    """Els bytes que encara es poden desfer, comptats en llegir-los."""

    def __init__(self, size: int):
        self.left = min(MAX_UNPACKED_BYTES, size * MAX_RATIO)

    def spend(self, count: int) -> None:
        self.left -= count
        if self.left < 0:
            raise _error("unpacks_too_large")


def check_not_old_or_protected(head: bytes) -> None:
    if head.startswith(OLE_MAGIC):
        raise _error("protected")


def package_type(source, size: int) -> str:
    """El tipus (de `TYPES`) del paquet ZIP de `source`, de `size` bytes, o `ValidationError`."""
    return _package_type(source, _Budget(size), nested=False)


def _package_type(source, budget, *, nested) -> str:
    try:
        with zipfile.ZipFile(source) as package:
            return _inspect(package, budget, nested=nested)
    except _BROKEN:
        raise _error("damaged") from None


def _inspect(package, budget, *, nested) -> str:
    entries = package.infolist()
    if len(entries) > MAX_ENTRIES:
        raise _error("too_many_parts")
    entries = [entry for entry in entries if not entry.is_dir()]
    parts = {e.filename.replace("\\", "/").lstrip("/").lower(): e for e in entries}
    if any(entry.flag_bits & 0x1 for entry in entries):
        raise _error("protected")
    # Un nom repetit deixaria que Word en llegís una part i nosaltres una altra. I, fora de
    # «deflate», `zipfile` desfà cada bloc sense cap topall.
    if len(parts) != len(entries) or any(
        entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) for entry in entries
    ):
        raise _error("damaged")
    if (_CONTENT_TYPES in parts) == (_MIMETYPE in parts):  # cap dels dos formats, o tots dos
        raise _error("not_document")
    if any("vbaproject" in name or name.startswith(("basic/", "scripts/")) for name in parts):
        raise _error("macros")
    if any("activex" in name for name in parts):
        raise _error("active_content")

    declared = {}
    for name, entry in parts.items():
        content = _read_part(package, entry, name, budget)
        if name in _DECLARATIONS:
            declared[name] = content
        elif name.endswith(_RELATIONSHIPS):
            _check_relationships(content)
        elif content.startswith(ZIP_MAGIC):
            if nested:
                raise _error("active_content")
            _package_type(io.BytesIO(content), budget, nested=True)
        elif content.startswith(_EXECUTABLE_MAGIC) or "embeddings/" in name:
            raise _error("active_content")
    return _ooxml_type(declared) if _CONTENT_TYPES in declared else _odf_type(declared)


def _read_part(package, entry, name, budget) -> bytes:
    """Llegeix la part sencera, a trossos i amb topall (`zipfile` en comprova el CRC en acabar), i
    en torna el començament; sencera, només si és una declaració o un document de dins."""
    with package.open(entry) as part:
        content = part.read(_CHUNK)
        budget.spend(len(content))
        if name in _DECLARATIONS or name.endswith(_RELATIONSHIPS):
            limit = MAX_DECLARATION_BYTES
        else:
            limit = MAX_NESTED_BYTES if content.startswith(ZIP_MAGIC) else 0
        kept = [content]
        while chunk := part.read(_CHUNK):
            budget.spend(len(chunk))
            if limit:
                kept.append(chunk)
                if len(kept) * _CHUNK > limit:
                    raise _error("unpacks_too_large")
    return b"".join(kept)


def _check_relationships(content: bytes) -> None:
    """El Word baixa sol la plantilla de fora en obrir el document. Un enllaç normal hi va."""
    for node in fromstring(content, forbid_dtd=True):
        kind, mode = node.get("Type", "").lower(), node.get("TargetMode", "").lower()
        if kind.endswith("/attachedtemplate") and mode == "external":
            raise _error("remote_template")


def _ooxml_type(declared) -> str:
    root = fromstring(declared[_CONTENT_TYPES], forbid_dtd=True)
    types = {node.get("ContentType", "").strip().lower() for node in root}
    if any("macro" in value or "vbaproject" in value for value in types):
        raise _error("macros")
    if any("activex" in value for value in types):
        raise _error("active_content")
    found = [kind for kind in TYPES if f"{kind}.main+xml" in types]
    if len(found) != 1:
        raise _error("not_document")
    return found[0]


def _odf_type(declared) -> str:
    kind = declared[_MIMETYPE].decode("ascii").strip()
    if kind not in TYPES or not kind.startswith(_ODF):
        raise _error("not_document")
    if _MANIFEST not in declared:
        raise _error("damaged")
    manifest = fromstring(declared[_MANIFEST], forbid_dtd=True)
    if any(node.tag.endswith("}encryption-data") for node in manifest.iter()):
        raise _error("protected")
    return kind
