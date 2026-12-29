"""Un JPEG sense metadades, sense tornar-lo a codificar. El fan servir les fotos que es pugen
(`activities.card_photos`) i les de dins d'un PDF (`website.pdf_clean`, un procés a part que no
carrega Django: aquí, només la biblioteca estàndard)."""

import re

# APP1 (EXIF i XMP), APP13 (IPTC) i COM (comentaris).
_DROP = {0xE1, 0xED, 0xFE}
# On s'acaben les dades de la imatge: `FF 00` i els `RST` (`D0` a `D7`) en formen part.
_MARKER = re.compile(rb"\xff[^\x00\xd0-\xd7\xff]")


def strip_jpeg(data: bytes) -> bytes:
    """El JPEG sense els segments de metadades; les dades de la imatge es copien tal qual. S'atura
    al final de la imatge: el que alguns mòbils hi afegeixen (una segona foto, un vídeo) també pot
    dir on s'ha fet."""
    out, i = bytearray(data[:2]), 2
    while i + 2 <= len(data):
        if data[i] != 0xFF:
            raise ValueError("JPEG malmès")
        marker = data[i + 1]
        if marker == 0xFF:  # farciment
            i += 1
            continue
        if marker == 0xD9:  # EOI
            return bytes(out + data[i : i + 2])
        length = int.from_bytes(data[i + 2 : i + 4], "big")
        if length < 2 or i + 2 + length > len(data):
            raise ValueError("JPEG malmès")
        if marker not in _DROP:
            out += data[i : i + 2 + length]
        i += 2 + length
        if marker == 0xDA:  # SOS: les dades de la imatge, fins al marcador següent
            end = _MARKER.search(data, i)
            if end is None:  # sense EOI, però es pot obrir
                return bytes(out + data[i:])
            out += data[i : end.start()]
            i = end.start()
    raise ValueError("JPEG malmès")
