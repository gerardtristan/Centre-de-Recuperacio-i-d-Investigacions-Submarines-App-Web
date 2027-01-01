"""Les il·lustracions del conjunt «any» (docs/guies/demo-imatges/), amb els textos de la taula 17
de la guia. Les pinta `tools/demo_imatges.py`; aquí només es demanen.

    demo_images.matching("Mero")           # les que serveixen per a una espècie
    demo_images.matching("Ullastres")      # … un lloc, un tipus de material o una activitat («X06»)
    demo_images.upload("mero")             # el fitxer a punt per a qualsevol servei de pujada
"""

import io
from functools import cache
from pathlib import Path
from typing import NamedTuple

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from . import demo_year

ROOT = settings.BASE_DIR / "docs" / "guies" / "demo-imatges"


class DemoImage(NamedTuple):
    path: Path
    alt_text: str
    caption: str
    folder: str
    tags: tuple[str, ...]
    serves: tuple[str, ...]


def _list(cell: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in cell.split(";") if part.strip())


@cache
def catalogue() -> dict[str, DemoImage]:
    """Totes, pel nom del fitxer sense carpeta ni extensió."""
    return {
        Path(row["Fitxer"]).stem: DemoImage(
            ROOT / row["Fitxer"],
            row["Text alternatiu"],
            row["Peu"],
            row["Carpeta"],
            _list(row["Etiquetes"]),
            _list(row["Serveix per a"]),
        )
        for row in demo_year.table("17")
    }


def get(name: str) -> DemoImage:
    return catalogue()[name]


def matching(text: str) -> list[str]:
    """Els noms de les que serveixen per a `text`, sense distingir majúscules. Si no n'hi ha cap,
    una llista buida."""
    wanted = text.strip().casefold()
    return [
        name
        for name, image in catalogue().items()
        if wanted in {served.casefold() for served in image.serves}
    ]


def upload(name: str) -> SimpleUploadedFile:
    """Sempre en JPEG: és l'únic format que admeten totes les pujades de fotos de l'app."""
    content = io.BytesIO()
    Image.open(get(name).path).convert("RGB").save(content, "JPEG", quality=88)
    return SimpleUploadedFile(f"{name}.jpg", content.getvalue(), content_type="image/jpeg")
