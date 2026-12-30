"""Editor de blocs d'una pàgina (T-M07-06a, decisió 106; RN-M07-15 i 16). `apply` canvia una
llista de blocs sense desar res; `change` i `step` desen l'esborrany amb `pages.save_draft` (WP1
i la validació de desar) i porten l'historial de desfer i refer a la sessió, per pàgina."""

import copy
import datetime
import hashlib
import json
import re

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import business_settings

from . import blocks as catalog
from . import editor_forms, pages, render
from .models import Page, PageDraft, PageEditing

HISTORY_MAX = 1000  # passes: a la pràctica, sense límit; només evita una sessió sense fi
COLUMNS_MAX = catalog.CATALOG["section"]["columns"].max
# Un lloc de la pàgina, com `blocks.walk_places` (ENC-162): «2» o, dins d'una columna, «2.1.0»
# (bloc, columna i posició). «-1» i «2.1.-1»: a dalt de tot, per afegir-hi o moure-hi un bloc.
PLACE = re.compile(r"(-1|[0-9]{1,4}(\.[0-9]\.(-1|[0-9]{1,4}))?)")


def editing_blocks(page) -> list:
    """L'esborrany o, si no n'hi ha, l'última versió (amb els tipus antics traduïts) o res."""
    return pages.draft_state(page)[0]


def parse_place(text: str) -> tuple:
    if not PLACE.fullmatch(text):
        raise ValueError(text)
    return tuple(int(number) for number in text.split("."))


def place_name(place: tuple):
    """El lloc com l'envia la pantalla: un número o, dins d'una columna, un text («2.1.0»)."""
    return place[0] if len(place) == 1 else ".".join(map(str, place))


def siblings(blocks: list, place: tuple) -> list:
    """La llista on és el lloc: la de la pàgina o la d'una columna."""
    if len(place) == 1:
        return blocks
    section = blocks[place[0]]
    if section.get("kind") != "section":
        raise ValueError(place)
    return (section.get("columns") or [])[place[1]]


def block_at(blocks: list, place: tuple) -> dict:
    around = siblings(blocks, place)
    if not 0 <= place[-1] < len(around):
        raise IndexError(place)
    return around[place[-1]]


def landing(place: tuple, to: tuple) -> tuple:
    """On queda el bloc de `place` si es mou a sota del de `to`: en treure'l d'on era, els de
    després (o la secció de `to`) pugen un lloc."""
    at, level = [*to[:-1], to[-1] + 1], len(place) - 1
    if len(at) > level and tuple(at[:level]) == place[:level] and at[level] > place[level]:
        at[level] -= 1
    return tuple(at)


def _move(blocks: list, place: tuple, to: tuple) -> None:
    block = block_at(blocks, place)
    if not -1 <= to[-1] < len(siblings(blocks, to)):
        raise IndexError(to)
    if len(to) > 1 and block["kind"] == "section":  # abans de treure-la: podria anar dins seu
        raise ValidationError(catalog.nested_error())
    del siblings(blocks, place)[place[-1]]
    at = landing(place, to)
    siblings(blocks, at).insert(at[-1], block)


def insert(blocks: list, place: tuple, new: list) -> None:
    """Posa els blocs `new` a sota del de `place`."""
    around = siblings(blocks, place)
    if place[-1] >= len(around):
        raise IndexError(place)
    around[place[-1] + 1 : place[-1] + 1] = new


def _with_columns(section: dict, count: int) -> dict:
    """La secció amb `count` columnes. Els blocs de les que es treuen passen a l'última que queda,
    en l'ordre de lectura: no se'n perd cap."""
    if section["kind"] != "section" or not 1 <= count <= COLUMNS_MAX:
        raise ValueError(count)
    columns = section.get("columns") or []
    kept = columns[:count] + [[] for _new in range(count - len(columns))]
    kept[-1] = kept[-1] + [block for column in columns[count:] for block in column]
    return {**section, "columns": kept}


def apply(blocks, action: str, index, *, kind="", order=(), block=None, photo=None, to=(),
          columns=0) -> list:  # fmt: skip
    """`IndexError` o `ValueError` si l'acció no té sentit amb aquesta llista. `index` i `to`: un
    lloc (`parse_place`; un número, a la llista de la pàgina). `photo` (ENC-161): `ref`, `field`,
    `position`, `crop` i `focal`, tal com arriben de la pantalla."""
    blocks = copy.deepcopy(blocks)
    place = (index,) if isinstance(index, int) else index
    if action == "add":
        if kind == "shared" or kind not in catalog.CATALOG or not render.addable(kind):
            raise ValueError(kind)
        new = {"kind": kind}
        if kind == "section":
            new = _with_columns(new, columns or 2)
        if photo and photo["ref"]:  # una foto deixada anar entre dos blocs
            new = editor_forms.with_photo(new, "media", None, photo["ref"])
        insert(blocks, place, [new])
        return blocks
    if action == "paste":  # ENC-158: el bloc copiat, si la pàgina l'admet; desar el valida
        inside = list(catalog.walk([block])) if isinstance(block, dict) else [{}]
        if not all(b.get("kind") in catalog.CATALOG and render.addable(b["kind"]) for b in inside):
            raise ValueError(block)
        insert(blocks, place, catalog.without_anchors([block]))
        return blocks
    if action == "reorder":
        if sorted(order) != list(range(len(blocks))):
            raise ValueError(order)
        return [blocks[i] for i in order]
    chosen = block_at(blocks, place)
    around, index = siblings(blocks, place), place[-1]  # els del seu costat: pàgina o columna
    if action == "move":
        _move(blocks, place, to)
    elif action == "columns":
        around[index] = _with_columns(chosen, columns)
    elif action in ("up", "down"):
        other = index - 1 if action == "up" else index + 1
        if not 0 <= other < len(around):
            raise IndexError(other)
        around[index], around[other] = around[other], around[index]
    elif action == "duplicate":
        around.insert(index + 1, catalog.without_anchors([chosen])[0])
    elif action == "hide":
        chosen["hidden"] = not chosen.get("hidden", False)
    elif action == "remove":
        del around[index]
    elif action == "update":
        around[index] = block
    elif action == "photo":
        position = int(photo["position"]) if photo["position"] else None
        around[index] = editor_forms.with_photo(chosen, photo["field"], position, photo["ref"])
    elif action == "frame":
        around[index] = editor_forms.with_frame(chosen, photo["ref"], photo["crop"], photo["focal"])
    else:
        raise ValueError(action)
    return blocks


def where(blocks: list, place: tuple) -> str:
    """On és un bloc, dit per al lector de pantalla (ENC-162, criteri 3)."""
    text = _("«%(name)s» és ara el bloc %(n)s de %(total)s de la pàgina.")
    values = {"name": editor_forms.summary(block_at(blocks, place)), "n": place[-1] + 1,
              "total": len(siblings(blocks, place))}  # fmt: skip
    if len(place) > 1:
        text = _("«%(name)s» és ara el bloc %(n)s de %(total)s de la columna %(column)s de "
                 "%(columns)s, dins del bloc %(section)s.")  # fmt: skip
        values |= {"column": place[1] + 1, "columns": len(blocks[place[0]]["columns"]),
                   "section": place[0] + 1}  # fmt: skip
    return text % values


def destinations(blocks: list, place: tuple, *, columns: bool) -> list:
    """(`to`, nom) de cada lloc on es pot moure el bloc sense arrossegar-lo (regla 3 del lot J).
    `columns`: també dins de les columnes (una secció, no)."""
    found = [((-1,), _("A dalt de tot"))]
    for at, block in catalog.walk_places(blocks):
        after = _("Després de «%(name)s»") % {"name": editor_forms.summary(block)}
        if len(at) == 1:
            found.append((at, after))
        elif columns:
            found.append((at, _within(at, after)))
        if columns and block["kind"] == "section":
            found += [((*at, n, -1), _within((*at, n), _("A dalt")))
                      for n in range(len(block.get("columns") or []))]  # fmt: skip
    return [(place_name(to), text) for to, text in found if landing(place, to) != place]


def _within(at: tuple, text: str) -> str:
    values = {"section": at[0] + 1, "column": at[1] + 1, "text": text}
    return _("Bloc %(section)s, columna %(column)s: %(text)s") % values


def origins(before: list, after: list) -> list:
    """Per a cada bloc d'`after`, el número que tenia a `before`, o `None` si és nou o ha canviat
    (ENC-158): la vista prèvia mou els que ja té i només rep pintats els altres."""
    left, found = dict(enumerate(before)), []
    for index, block in enumerate(after):
        # Primer al mateix lloc: un bloc repetit no es confon amb el seu duplicat.
        same = index if left.get(index) == block else None
        found.append(next((i for i, old in left.items() if old == block), None)
                     if same is None else same)  # fmt: skip
        left.pop(found[-1], None)
    return found


def _history(request, page, revision: int) -> dict:
    """L'historial de la sessió, si `revision` encara és la que hi va deixar. Si no, algú altre ha
    desat després i tornar enrere li desfaria la feina: es buida, amb l'avís (decisió 135)."""
    empty = {"undo": [], "redo": [], "pool": {}, "revision": revision}
    history = request.session.setdefault(f"website.editor2.{page.pk}", empty)
    if history.get("revision") != revision:
        if history["undo"] or history["redo"]:
            text = _("La pàgina «%(title)s» s'ha desat des d'un altre lloc després del teu últim "
                     "canvi. S'ha buidat l'historial de «Desfés» i «Refés», per no desfer la "
                     "feina d'una altra persona.")  # fmt: skip
            messages.warning(request, text % {"title": page.title})
        history.update(empty)
        request.session.modified = True
    return history


def _remember(history: dict, name: str, entry: dict) -> None:
    """Apunta un pas. Cada bloc es guarda una sola vegada, per la seva empremta: un pas més només
    ocupa el que ha canviat, i una sessió llarga no pesa."""
    marks = [fingerprint(block) for block in entry["blocks"]]
    pool = history.get("pool", {}) | dict(zip(marks, entry["blocks"], strict=True))
    history[name] = (history[name] + [entry | {"blocks": marks}])[-HISTORY_MAX:]
    used = {mark for e in history["undo"] + history["redo"] for mark in e["blocks"]}
    history["pool"] = {mark: block for mark, block in pool.items() if mark in used}


@transaction.atomic
def _write(request, page, compute, revision, look=None) -> tuple[dict, int, PageDraft]:
    """Amb la pàgina bloquejada: `compute(blocs actuals)` dona la llista nova i `look`, el que
    canvia de l'aspecte. `revision`: la que té la pantalla; si no coincideix,
    `pages.DraftConflict` i no es desa res. Torna primer el pas per desfer-ho."""
    page = Page.objects.select_for_update().get(pk=page.pk)
    blocks, current = pages.draft_state(page)
    if revision is not None and revision != current:
        raise pages.DraftConflict
    before = {"blocks": blocks, "look": pages.draft_look(page)}
    return before, current, pages.save_draft(page, compute(blocks), request.user, look)


def change(request, page, compute, *, revision: int | None, look=None) -> tuple[PageDraft, int]:
    """Desa l'esborrany i apunta l'estat anterior per desfer-lo. Torna l'esborrany i la revisió
    que hi havia abans. `ValidationError` (també `DraftConflict`): res."""
    previous, before, draft = _write(request, page, compute, revision, look)
    history = _history(request, page, before)
    history["redo"] = []
    _remember(history, "undo", previous)
    history["revision"] = draft.revision
    request.session.modified = True
    return draft, before


def step(request, page, action: str, *, revision: int) -> bool:
    """`undo` o `redo`, només sobre la revisió que té la pantalla. Fals si no hi ha res a fer."""
    source, target = ("undo", "redo") if action == "undo" else ("redo", "undo")
    history = _history(request, page, revision)
    if not history[source]:
        return False
    entry = history[source][-1]
    blocks = [history["pool"][mark] for mark in entry["blocks"]]
    current, _before, draft = _write(request, page, lambda _blocks: blocks, revision, entry["look"])
    history[source].pop()
    _remember(history, target, current)
    history["revision"] = draft.revision
    request.session.modified = True
    return True


def can(request, page, revision: int) -> dict:
    history = _history(request, page, revision)
    return {"undo": bool(history["undo"]), "redo": bool(history["redo"])}


def fingerprint(block: dict) -> str:
    """Empremta d'un bloc: el desat automàtic només el canvia si ningú no l'ha tocat abans."""
    return hashlib.sha256(json.dumps(block, sort_keys=True).encode()).hexdigest()[:16]


def touch(page, account) -> list[str]:
    """Apunta que `account` té l'editor obert i torna qui més l'ha tocat fa poc (CA-M07-32)."""
    now = timezone.now()
    PageEditing.objects.update_or_create(page=page, account=account, defaults={"seen_at": now})
    seconds = business_settings.get("website.autosave_seconds")
    recent = PageEditing.objects.filter(page=page, seen_at__gte=now - datetime.timedelta(
        seconds=3 * seconds))  # fmt: skip  # tres desats perduts: ja no hi és
    return sorted(recent.exclude(account=account).values_list("account__login", flat=True))
