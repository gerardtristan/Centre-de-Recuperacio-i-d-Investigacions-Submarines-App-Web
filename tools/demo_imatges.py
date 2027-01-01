"""Pinta les il·lustracions del conjunt de demostració «any» (docs/guies/demo-imatges/).

    python tools/demo_imatges.py                  # totes
    python tools/demo_imatges.py mero pop         # només aquestes

Cada imatge és una funció de `demo_dibuix` amb la llavor fixa: el mateix codi dona la mateixa
imatge. Els textos (alternatiu, peu, etiquetes) són a docs/guies/dades-demo-any-imatges.md.
"""

import sys
from pathlib import Path

from demo_dibuix import escenes, especies, llocs
from demo_dibuix.base import finish

OUT = Path(__file__).resolve().parents[1] / "docs" / "guies" / "demo-imatges"
SCENES = {
    "llocs": llocs.PLACES,
    "especies": especies.SPECIES_SCENES,
    "residus": escenes.WASTE,
    "vaixells": llocs.BOATS,
    "piscina": escenes.POOL,
    "aula": escenes.CLASSROOM,
    "material": escenes.GEAR,
    "projectes": escenes.PROJECTS,
}


def main(names) -> None:
    known = {name: (folder, scene) for folder, one in SCENES.items() for name, scene in one.items()}
    for name in names or known:
        folder, scene = known[name]
        path = OUT / folder / f"{name}.webp"
        path.parent.mkdir(parents=True, exist_ok=True)
        finish(scene()).save(path, quality=78, method=6)
        print(f"{folder}/{path.name}: {path.stat().st_size // 1024} KB", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
