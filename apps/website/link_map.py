"""El mapa de la web (ENC-176, «Alambique»; RN-M07-30): quina pàgina porta a quina.

Es calcula cada vegada i no es desa, amb un nombre de consultes que no depèn de les pàgines. Llegeix
**el publicat i l'esborrany**: el publicat és el que troba un visitant, i decideix a quines pàgines
no arriba ningú i què s'avisa en retirar-ne una; a l'esborrany van els canvis que es fan des del
mapa, i s'hi han de veure abans de publicar-los. Cada enllaç diu en quin dels dos és.

Qui només edita algunes pàgines (abast «per pàgina») veu el que ja és públic i els esborranys de les
seves; de les altres, ni que existeixen (P-1388). Cap enllaç de fora no es visita.
"""

import copy
from collections import Counter
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from django.conf import settings
from django.db.models import Q
from django.urls import Resolver404, resolve, reverse
from django.utils.translation import gettext as _

from apps.core import business_settings

from . import blocks as catalog
from . import editor, library, menus, pages, public_pages
from .models import FaqEntry, MenuItem, Page, PageDraft, PageVersion, Redirect

S = Page.Status
OK, MISSING, RETIRED, UNPUBLISHED, OFF = "ok", "missing", "retired", "unpublished", "off"
EMPTY = "empty"  # un botó que encara no té destinació
HELP = "ajuda"


@dataclass
class Link:
    source: str  # `Card.key`
    url: str
    label: str
    target: str = ""  # `Card.key` de la pàgina on porta; buit, una pantalla o res
    status: str = OK
    live: bool = False  # el troba un visitant
    draft: bool = False  # hi serà quan es publiqui el que s'edita
    shared: bool = False  # ve d'un bloc compartit
    place: str = ""  # el lloc del bloc a l'esborrany
    field: str = ""  # si la destinació es pot canviar des d'aquí, el camp que la porta

    @property
    def broken(self) -> bool:
        return self.status != OK


@dataclass
class Card:
    """Una pàgina o, sense `page`, el menú, el peu o les preguntes freqüents."""

    key: str
    title: str
    page: Page | None = None
    editable: bool = False
    revision: int = 0
    kinds: list = field(default_factory=list)  # els tipus dels blocs, per a la miniatura
    external: int = 0  # els enllaços de fora, comptats
    links: list = field(default_factory=list)
    inbound: list = field(default_factory=list)  # els que hi porten des d'una altra targeta
    alone: bool = False  # és publicada i no hi arriba ningú
    position: list | None = None  # on l'ha posada aquest compte: [x, y]

    @property
    def in_menu(self) -> bool:
        return any(link.source == menus.MAIN for link in self.inbound)


def _key(page_id) -> str:
    return f"pagina-{page_id}"


class _Where:
    """On porta una adreça, amb les rutes de la web i sense visitar-la."""

    def __init__(self, visible):
        self.pages = {page.slug: page for page in visible}
        moved = Redirect.objects.filter(page__in=visible, page__status=S.PUBLISHED)
        self.moved = {r.from_path.strip("/"): r.page for r in moved.select_related("page")}
        self.off = {reverse(name) for name, key in menus.SWITCHES.items()
                    if not business_settings.get(key)}  # fmt: skip
        self.home = public_pages.home_page()
        self.known = {}

    def __call__(self, url: str):
        """(pàgina o `None`, estat) o, si l'enllaç és de fora, `None`."""
        site = settings.PUBLIC_SITE_URL
        if url == site or url.startswith(f"{site}/"):
            url = url[len(site) :] or "/"
        if not url.startswith("/"):
            return None
        path = urlsplit(url).path
        if path not in self.known:
            self.known[path] = self._inside(path)
        return self.known[path]

    def _inside(self, path: str) -> tuple:
        if path == "/":
            return self.home, OK
        for tried in (path, f"{path}/"):  # sense la barra del final, Django l'hi afegeix
            try:
                match = resolve(tried)
            except Resolver404:
                continue
            if match.view_name != "website:page":
                return None, OFF if tried in self.off else OK
            page = self.pages.get(match.kwargs["slug"])
            if page is None or page.status != S.PUBLISHED:
                page = self.moved.get(match.kwargs["slug"], page)
            if page is None:
                return None, MISSING
            return page, {S.PUBLISHED: OK, S.RETIRED: RETIRED}.get(page.status, UNPUBLISHED)
        return None, MISSING


def _visible_blocks(per_page: dict, *, latest: bool) -> dict:
    """{pàgina: [(lloc, bloc, és compartit)]} dels blocs que surten a la web. El contingut dels
    compartits es llegeix d'un sol cop per a totes les pàgines."""
    flat = [(pk, i, block) for pk, blocks in per_page.items() for i, block in enumerate(blocks)]
    blocks = [block for _pk, _i, block in flat]
    shared = {at for at, b in catalog.walk_places(blocks) if b.get("kind") == "shared"}
    found = {pk: [] for pk in per_page}
    resolved = library.resolve(blocks, latest=latest)
    for at, block in catalog.walk_places(resolved, public_only=True):
        pk, index, _block = flat[at[0]]
        found[pk].append(((index, *at[1:]), block, at in shared or at[:1] in shared))
    return found


def _read(card: Card, found: list, where) -> list:
    """Els enllaços dels blocs d'una pàgina. Els de fora només es compten."""
    links, card.external = [], 0
    for place, block, shared in found:
        for name, url, label in catalog.links(block):
            known = where(url) if url else (None, EMPTY)
            if known is None:
                card.external += 1
                continue
            page, status = known
            links.append(Link(
                card.key, url, label, _key(page.pk) if page else "", status, shared=shared,
                place=str(editor.place_name(place)), field="" if shared else name,
            ))  # fmt: skip
    return links


def _merge(live: list, draft: list) -> list:
    """Un enllaç que és a la web i a l'esborrany surt una sola vegada. Si ja no és a l'esborrany,
    no hi ha res per canviar-hi."""

    def numbered(links):  # el mateix enllaç dos cops a la pàgina són dos enllaços
        seen = Counter()
        for link in links:
            same = (link.url, link.label, link.shared)
            seen[same] += 1
            yield (*same, seen[same]), link

    found = {}
    for key, link in numbered(draft):
        link.draft = True
        found[key] = link
    for key, link in numbered(live):
        if key not in found:
            link.place = link.field = ""
        found.setdefault(key, link).live = True
    return list(found.values())


def _fixed(card: Card, url: str, label: str, where, *, hides_broken=False) -> None:
    """Un enllaç del menú, del peu o de l'ajuda: no tenen esborrany. `hides_broken`: la web no
    ensenya el que no porta enlloc (`menus.public_menu`)."""
    known = where(url)
    if known is None:
        card.external += 1
        return
    page, status = known
    live = status == OK or not hides_broken
    card.links.append(Link(card.key, url, label, _key(page.pk) if page else "", status, live, True))


def visible(actor):
    """Les pàgines que el compte veu al mapa: les publicades i les que pot editar."""
    return Page.objects.filter(Q(status=S.PUBLISHED) | Q(pk__in=pages.editable(actor)))


def is_card(actor, key: str) -> bool:
    prefix, _dash, number = key.partition("-")
    if number.isdecimal() and len(number) < 19:  # hi cap a la base
        return key == _key(int(number)) and visible(actor).filter(pk=number).exists()
    return key in (menus.MAIN, menus.FOOTER, HELP)


def with_target(blocks: list, place: tuple, name: str, address: str) -> list:
    """Els blocs amb una altra destinació per al botó o la targeta de `place` (`Link.field`). El
    text no canvia. `ValueError` o `IndexError`: allà no n'hi ha cap."""
    blocks = copy.deepcopy(blocks)
    holder = editor.block_at(blocks, place)
    if not name or name not in [found for found, _url, _label in catalog.links(holder)]:
        raise ValueError(name)
    if name not in catalog.CATALOG[holder["kind"]]:  # d'una targeta: `items_0_target`
        items, number, name = name.split("_")
        holder = holder[items][int(number)]
    holder[name] = address
    return blocks


def build(actor) -> dict[str, Card]:
    """{clau: targeta} del menú, el peu, les preguntes freqüents i les pàgines, amb els enllaços."""
    mine = set(pages.editable(actor).values_list("pk", flat=True))
    shown = list(visible(actor))
    where = _Where(shown)
    fixed = {menus.MAIN: Card(menus.MAIN, _("Menú")), menus.FOOTER: Card(menus.FOOTER, _("Peu")),
             HELP: Card(HELP, _("Preguntes freqüents"))}  # fmt: skip
    seen = {p.pk for p in shown}
    for item in MenuItem.objects.select_related("page", "menu"):
        if item.href and item.menu.code in fixed and item.page_id in seen | {None}:
            _fixed(fixed[item.menu.code], item.href, item.label, where, hides_broken=True)
    for entry in FaqEntry.objects.filter(published=True):
        for url, label in catalog.markdown_links(entry.answer):
            _fixed(fixed[HELP], url, label, where)

    cards = {p.pk: Card(_key(p.pk), p.title, p, p.pk in mine) for p in shown}
    latest = PageVersion.objects.filter(page__status=S.PUBLISHED).order_by("page_id", "-number")
    live = {v.page_id: catalog.upgrade_all(v.blocks) for v in latest.distinct("page_id")}
    edited = {pk: blocks for pk, blocks in live.items() if pk in mine}
    # Una pàgina retirada no porta enlloc.
    for draft in PageDraft.objects.filter(page__in=mine).exclude(page__status=S.RETIRED):
        edited[draft.page_id], cards[draft.page_id].revision = draft.blocks, draft.revision
    in_live = _visible_blocks(live, latest=False)
    in_draft = _visible_blocks(edited, latest=True)
    for pk, card in cards.items():
        now = _read(card, in_live.get(pk, []), where)
        # D'una que s'edita, els enllaços de fora són els de l'esborrany.
        later = _read(card, in_draft[pk], where) if pk in in_draft else []
        card.links = _merge(now, later)
        card.kinds = [block.get("kind") for block in edited.get(pk, live.get(pk, []))]

    found = fixed | {card.key: card for card in cards.values()}
    for link in [link for card in found.values() for link in card.links]:
        if link.target and link.target != link.source:
            found[link.target].inbound.append(link)
    for card in cards.values():
        card.alone = (card.page.status == S.PUBLISHED and card.page != where.home
                      and not any(link.live for link in card.inbound))  # fmt: skip
    return found


def leading_to(page: Page, actor) -> list[str]:
    """Des d'on troba un visitant aquesta pàgina: el que s'avisa en retirar-la."""
    found = build(actor)
    links = [link for link in found[_key(page.pk)].inbound if link.live]
    return [_("%(source)s: «%(label)s»") % {"source": found[link.source].title,
                                            "label": link.label} for link in links]  # fmt: skip
