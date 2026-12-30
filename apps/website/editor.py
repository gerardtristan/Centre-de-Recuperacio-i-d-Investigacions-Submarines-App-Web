"""Editor de blocs d'una pàgina (T-M07-06a, decisió 106; RN-M07-15 i 16). `apply` canvia una
llista de blocs sense desar res; `change` i `step` desen l'esborrany amb `pages.save_draft` (WP1
i la validació de desar) i porten l'historial de desfer i refer a la sessió, per pàgina."""

import copy
import datetime
import hashlib
import json

from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import business_settings

from . import blocks as catalog
from . import editor_forms, pages, render
from .models import Page, PageDraft, PageEditing

HISTORY_MAX = 1000  # passes: a la pràctica, sense límit; només evita una sessió sense fi


def editing_blocks(page) -> list:
    """L'esborrany o, si no n'hi ha, l'última versió (amb els tipus antics traduïts) o res."""
    return pages.draft_state(page)[0]


def apply(blocks, action: str, index: int, *, kind="", order=(), block=None, photo=None) -> list:
    """`IndexError` o `ValueError` si l'acció no té sentit amb aquesta llista. `photo` (ENC-161):
    `ref`, `field`, `position`, `crop` i `focal`, tal com arriben de la pantalla."""
    blocks = copy.deepcopy(blocks)
    if action == "add":
        if not any(kind in kinds for _label, kinds in editor_forms.groups()):
            raise ValueError(kind)
        new = {"kind": kind}
        if photo and photo["ref"]:  # una foto deixada anar entre dos blocs
            new = editor_forms.with_photo(new, "media", None, photo["ref"])
        blocks.insert(index + 1 if blocks else 0, new)
        return blocks
    if action == "paste":  # ENC-158: el bloc copiat, si la pàgina l'admet; desar el valida
        inside = list(catalog.walk([block])) if isinstance(block, dict) else [{}]
        if not all(b.get("kind") in catalog.CATALOG and render.addable(b["kind"]) for b in inside):
            raise ValueError(block)
        blocks.insert(index + 1 if blocks else 0, catalog.without_anchors([block])[0])
        return blocks
    if action == "reorder":
        if sorted(order) != list(range(len(blocks))):
            raise ValueError(order)
        return [blocks[i] for i in order]
    if not 0 <= index < len(blocks):
        raise IndexError(index)
    if action in ("up", "down"):
        other = index - 1 if action == "up" else index + 1
        if not 0 <= other < len(blocks):
            raise IndexError(other)
        blocks[index], blocks[other] = blocks[other], blocks[index]
    elif action == "duplicate":
        blocks.insert(index + 1, catalog.without_anchors([blocks[index]])[0])
    elif action == "hide":
        blocks[index]["hidden"] = not blocks[index].get("hidden", False)
    elif action == "remove":
        del blocks[index]
    elif action == "update":
        blocks[index] = block
    elif action == "photo":
        position = int(photo["position"]) if photo["position"] else None
        blocks[index] = editor_forms.with_photo(
            blocks[index], photo["field"], position, photo["ref"]
        )
    elif action == "frame":
        blocks[index] = editor_forms.with_frame(
            blocks[index], photo["ref"], photo["crop"], photo["focal"]
        )
    else:
        raise ValueError(action)
    return blocks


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
