"""Pàgines inicials de l'editor amb el contingut de cris1954.cat i el mateix menú (T-M07-37,
decisió 106; inventari a `docs/web/contingut-cris1954/`).

- `initial_pages.json` és contingut del club (dades, com `fotos.yml`), no textos de la
  interfície: es carrega un cop i després es canvia a l'editor. Les fotos s'hi escriuen com a
  `@<fitxer de static/img/web/cris1954/>`.
- `load(actor, photos)`: crea en esborrany les pàgines que encara no existeixen (o omple les buides
  de la llista inicial de la `0002`), el menú
  principal i el del peu de la web actual, i la capçalera i el peu si no n'hi ha cap versió. No
  canvia res que ja hi sigui (una pàgina amb contingut o un enllaç amb el mateix text) tret de
  l'ordre dels enllaços. Demana WP1 i WP9 (els serveis ho comproven) i deixa el registre.
  `photos`: {fitxer: clau de la biblioteca}; una foto que no hi és es deixa buida (l'esborrany
  ho admet i el revisor ho avisa).
- Res no es publica: ho decideix qui edita la web. «Avís legal» i «Política de galetes» porten a
  dalt un avís «Text provisional» fins que la junta els aprovi (P-1132 C i P-730 B, decisió 131):
  és un bloc com els altres, i es treu des de l'editor.
"""

import json
from pathlib import Path

from django.db import transaction

from . import menus, pages
from .models import Menu, MenuItem, Page, PageDraft

DATA = Path(__file__).with_name("initial_pages.json")
CHROME = {
    "header_text": "C.R.I.S. · Centre de Recuperació i d'Investigacions Submarines",
    # P-729: el text de la subvenció es manté (sense els logotips, que són de tercers).
    "footer_text": "Segueix-nos: https://www.facebook.com/CRIS1954 · "
    "https://www.instagram.com/c.r.i.s.oficial/\n"
    "El disseny d'aquesta pàgina web ha estat subvencionat per l'Ajuntament de Barcelona i "
    ".barcelona.",
}


def _photo(value, photos: dict):
    if isinstance(value, str) and value.startswith("@"):
        return photos.get(value[1:])
    if isinstance(value, list):
        return [k for k in (_photo(v, photos) for v in value) if k]
    return value


def _block(block: dict, photos: dict) -> dict:
    """El bloc amb les claus de les fotos; un camp sense foto no hi surt (com a les plantilles)."""
    out = {key: _photo(value, photos) for key, value in block.items()}
    return {key: value for key, value in out.items() if value not in (None, [])}


@transaction.atomic
def load(actor, photos: dict | None = None) -> dict:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    photos, made = photos or {}, {"pages": 0, "links": 0}
    by_slug = {}
    for spec in data["pages"]:
        page = Page.objects.filter(slug=spec["slug"]).first() or Page.objects.filter(
            redirects__from_path=f"/{spec['slug']}/"  # ha canviat d'adreça (ENC-030)
        ).first()  # fmt: skip
        if page is None:
            fields = {k: spec[k] for k in ("slug", "title", "template")}
            page = pages.save_page(None, actor=actor, **fields)[0]
        # Una pàgina buida de la llista inicial (`0002`, «formacio» i «galeria») s'omple; una
        # que ja té esborrany o versions, no es toca.
        if not PageDraft.objects.filter(page=page).exists() and not page.versions.exists():
            pages.save_draft(page, [_block(b, photos) for b in spec["blocks"]], actor)
            made["pages"] += 1
        by_slug[spec["slug"]] = page
    for code, spec in data["menus"].items():
        menu = Menu.objects.get_or_create(code=code, defaults={"name": spec["name"]})[0]
        existing = {item.label: item for item in MenuItem.objects.filter(menu=menu, parent=None)}
        for order, item in enumerate(spec["items"], start=1):
            if item["label"] in existing:
                if existing[item["label"]].order != order:
                    menus.save_item(existing[item["label"]], actor=actor, order=order)
                continue
            target = {"page": by_slug[item["page"]]} if "page" in item else {"url": item["url"]}
            menus.save_item(None, actor=actor, menu=menu, label=item["label"], order=order,
                            **target)  # fmt: skip
            made["links"] += 1
    if menus.current_chrome() is None:
        menus.save_chrome(actor=actor, note="Pàgines inicials", **CHROME)
    return made
