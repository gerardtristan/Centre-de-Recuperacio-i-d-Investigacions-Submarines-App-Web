"""Un PDF sense metadades ni contingut actiu (ENC-065; P-691 A, decisió 131; RN-M07-19).

S'executa com a procés a part (`media._clean_pdf`), amb un temps màxim: un PDF fet amb mala fe pot
fer treballar el lector minuts o omplir la memòria, i així no atura el servidor. Llegeix el PDF de
l'entrada estàndard i escriu el net a la sortida. No fa servir Django ni, de la plataforma, res més
que `core.jpeg`.

En treu les propietats (Info), l'XMP de qualsevol objecte, les dades privades dels programes, les de
cada foto JPEG (EXIF, amb el GPS, i el que hi hagi enganxat al darrere), l'autor dels comentaris,
les signatures (porten el nom i el NIF, i en reescriure el fitxer ja no valen), els fitxers adjunts
i el JavaScript. El text, les imatges, els enllaços, els marcadors i les etiquetes d'accessibilitat
es queden. Es reescriu sencer: cap versió anterior no hi sobreviu.
"""

import io
import re
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.filters import decode_stream_data
from pypdf.generic import (
    ArrayObject,
    DictionaryObject,
    IndirectObject,
    NameObject,
    StreamObject,
)

if __name__ == "__main__":  # amb `python -I`, l'arrel del projecte no és al camí
    sys.path.append(str(Path(__file__).resolve().parents[2]))
from apps.core.jpeg import strip_jpeg  # noqa: E402

ENCRYPTED_EXIT = 3
INLINE_PHOTO_EXIT = 4
MAX_MEMORY = 1024**3  # límit tècnic del procés, no un valor de negoci
DROPPED_KEYS = frozenset(
    {
        "/Metadata", "/PieceInfo",  # XMP i dades privades del programa que l'ha fet
        "/AF", "/EF", "/EmbeddedFiles", "/Collection",  # fitxers adjunts
        "/AA", "/JS", "/JavaScript", "/OpenAction", "/XFA",  # JavaScript i accions soles
        "/Perms", "/SigFlags",  # signatures
    }
)  # fmt: skip


_DCT = ("/DCTDecode", "/DCT")
# Al contingut d'una pàgina, el nom d'aquest filtre només surt en una imatge escrita allà mateix.
_INLINE_PHOTO = re.compile(rb"/DCT(?:Decode)?(?=[\x00\s/\[\]<>()%]|$)")


class EncryptedPdf(Exception):
    pass


class InlinePhoto(Exception):
    pass


def _unwanted(value) -> bool:
    """Una acció amb codi o que obre un programa, un adjunt en una nota o una signatura."""
    value = value.get_object() if isinstance(value, IndirectObject) else value
    # `value[…]` segueix les referències; `value.get(…)` no: s'hi podria amagar una acció.
    return isinstance(value, DictionaryObject) and (
        ("/S" in value and value["/S"] in ("/JavaScript", "/Launch"))
        or ("/Subtype" in value and value["/Subtype"] == "/FileAttachment")
        or "/ByteRange" in value
    )


def _clean_stream(stream: StreamObject) -> None:
    """Una foto JPEG, sense metadades. Una d'escrita dins del contingut de la pàgina (`BI … EI`) no
    se sap on s'acaba amb seguretat: es rebutja el PDF."""
    filters = stream["/Filter"] if "/Filter" in stream else None
    if isinstance(filters, ArrayObject):  # cada nom pot ser en un altre objecte
        filters = ArrayObject(each.get_object() for each in filters)
        stream[NameObject("/Filter")] = filters
    last = filters[-1] if isinstance(filters, ArrayObject) and filters else filters
    if last in _DCT:
        # `set_data` no accepta aquest filtre. Una foto que no s'entén rebutja el PDF.
        stream._data = strip_jpeg(stream.get_data())
        stream[NameObject("/Filter")] = NameObject("/DCTDecode")
        stream.pop("/DecodeParms", None)
    elif not ("/Subtype" in stream and stream["/Subtype"] == "/Image") and _INLINE_PHOTO.search(
        decode_stream_data(stream) if filters else stream._data
    ):
        raise InlinePhoto


def clean(data: bytes) -> bytes:
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise EncryptedPdf
    writer = PdfWriter(clone_from=reader)
    writer.metadata = None
    pending, seen = [writer.root_object], set()
    while pending:
        item = pending.pop()
        if isinstance(item, IndirectObject):
            if item.idnum in seen:
                continue
            seen.add(item.idnum)
            item = item.get_object()
        if isinstance(item, DictionaryObject):
            for key in list(item):
                if key in DROPPED_KEYS or _unwanted(item.raw_get(key)):
                    del item[key]
            if "/Subtype" in item and item["/Subtype"] != "/Widget" and "/Rect" in item:
                item.pop("/T", None)  # l'autor d'un comentari; en un camp de formulari, el nom
            if isinstance(item, StreamObject):
                _clean_stream(item)
            pending.extend(item.raw_get(key) for key in item)
        elif isinstance(item, ArrayObject):
            item[:] = [value for value in list(item) if not _unwanted(value)]
            pending.extend(item)
    if not len(writer.pages):
        raise ValueError("cap pàgina")
    # Sense això, el que ja no penja de cap lloc es tornaria a escriure.
    writer.compress_identical_objects(remove_duplicates=False)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def main() -> int:
    try:
        import resource
    except ImportError:  # Windows (desenvolupament): només hi ha el temps màxim
        pass
    else:
        resource.setrlimit(resource.RLIMIT_AS, (MAX_MEMORY, MAX_MEMORY))
    try:
        cleaned = clean(sys.stdin.buffer.read())
    except EncryptedPdf:
        return ENCRYPTED_EXIT
    except InlinePhoto:
        return INLINE_PHOTO_EXIT
    sys.stdout.buffer.write(cleaned)
    return 0


if __name__ == "__main__":
    sys.exit(main())
