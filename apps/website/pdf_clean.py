"""Un PDF sense metadades ni contingut actiu (ENC-065; P-691 A, decisió 131; RN-M07-19).

S'executa com a procés a part (`media._clean_pdf`), amb un temps màxim: un PDF fet amb mala fe pot
fer treballar el lector minuts o omplir la memòria, i així no atura el servidor. Llegeix el PDF de
l'entrada estàndard i escriu el net a la sortida. No fa servir Django ni res de la plataforma.

En treu les propietats (Info), l'XMP de qualsevol objecte, les dades privades dels programes, les de
cada foto JPEG (EXIF, amb el GPS), l'autor dels comentaris, les signatures (porten el nom i el NIF,
i en reescriure el fitxer ja no valen), els fitxers adjunts i el JavaScript. El text, les imatges,
els enllaços, els marcadors i les etiquetes d'accessibilitat es queden. Es reescriu sencer: cap
versió anterior no hi sobreviu.
"""

import io
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    DictionaryObject,
    IndirectObject,
    NameObject,
    StreamObject,
)

ENCRYPTED_EXIT = 3
MAX_MEMORY = 1024**3  # límit tècnic del procés, no un valor de negoci
DROPPED_KEYS = frozenset(
    {
        "/Metadata", "/PieceInfo",  # XMP i dades privades del programa que l'ha fet
        "/AF", "/EF", "/EmbeddedFiles", "/Collection",  # fitxers adjunts
        "/AA", "/JS", "/JavaScript", "/OpenAction", "/XFA",  # JavaScript i accions soles
        "/Perms", "/SigFlags",  # signatures
    }
)  # fmt: skip
JPEG_DROPPED = frozenset({0xE1, 0xED, 0xFE})  # EXIF i XMP, IPTC, comentari


class EncryptedPdf(Exception):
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


def _plain_jpeg(data: bytes) -> bytes:
    """Com `activities.card_photos.strip_jpeg`, que aquest procés no carrega. La imatge no es torna
    a codificar; una foto que no s'entén és un error (el PDF es rebutja)."""
    out, i = bytearray(data[:2]), 2
    while data[i] == 0xFF and data[i + 1] != 0xDA:  # 0xDA: d'aquí al final, la imatge
        if data[i + 1] == 0xFF:  # farciment
            i += 1
            continue
        end = i + 2 + int.from_bytes(data[i + 2 : i + 4], "big")
        if data[i + 1] not in JPEG_DROPPED:
            out += data[i:end]
        i = end
    if data[i] != 0xFF:
        raise ValueError("JPEG malmès")
    return bytes(out + data[i:])


def _clean_photo(stream: StreamObject) -> None:
    filters = stream["/Filter"] if "/Filter" in stream else None
    last = filters[-1] if isinstance(filters, ArrayObject) and filters else filters
    if last == "/DCTDecode":
        stream._data = _plain_jpeg(stream.get_data())  # `set_data` no accepta aquest filtre
        stream[NameObject("/Filter")] = NameObject("/DCTDecode")
        stream.pop("/DecodeParms", None)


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
                _clean_photo(item)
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
    sys.stdout.buffer.write(cleaned)
    return 0


if __name__ == "__main__":
    sys.exit(main())
