"""Catàleg de blocs de la web (T-M07-04 i decisió 106: RN-M07-10 i 15; CA-M07-23 i 24).

- `CATALOG`: els 26 tipus de l'addenda de la 106 (`planning.md#M07-addenda-106`) i els dos de
  RN-M07-27 (`carousel` i `map`, sense tercers), amb els camps, els límits i les variants tancades
  de cadascun. La llista és codi (RN-M07-15). Tot bloc porta també `hidden`: es desa, però no surt
  a la web pública.
- `validate(blocks, publishing=...)`: un tipus, un camp o una variant que no són a l'esquema es
  rebutgen sempre (CA-M07-23). En desar un esborrany, un camp que encara no s'ha omplert (absent,
  buit o sense prou elements) es deixa passar perquè el desat automàtic no perdi la feina; en
  publicar, no (P-680).
- `upgrade_all(blocks)`: tradueix els tipus de la llista inicial de M07-6 en llegir-los; les
  versions desades són només d'INSERT i no es reescriuen.
- `render_markdown(text)`: el Markdown restringit de RN-M07-10, amb l'HTML desactivat.

Els valors de les variants són els codis d'aquest fitxer (el primer de cada llista és el que val
si no se'n tria cap); les plantilles de disseny (`website/blocs/<kind>.html`) els fan servir tal
qual.
"""

import copy
import re
import uuid

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _
from markdown_it import MarkdownIt

from apps.activities.models import Activity
from apps.core import business_settings

# Límits de format i de seguretat (no són valors de negoci).
TITLE_MAX = 120  # el mateix que el títol d'una pàgina
MD_MAX = 20_000  # un text llarg no pot fer créixer sense límit una versió
CODE_MAX = 60
ANCHOR_MAX = 60

BACKGROUND = ("none", "soft", "marine", "accent")
WIDTH = ("normal", "wide", "full")
LAYOUT = ("list", "cards")


class Field:
    """`type`: text, md, int, choice, media, ref, youtube, target, url, anchor, filters, items o
    columns."""

    def __init__(self, type, *, required=True, max=None, min=None, choices=(), item=None,
                 max_setting=None):  # fmt: skip
        self.type, self.required, self.max, self.min = type, required, max, min
        self.choices, self.item, self.max_setting = choices, item, max_setting


def text(max=TITLE_MAX, required=True):
    return Field("text", max=max, required=required)


def md():
    return Field("md", max=MD_MAX)


def variant(*choices):
    return Field("choice", required=False, choices=choices)


def items(item, min, max):
    return Field("items", item=item, min=min, max=max)


OPTIONAL_TITLE = text(required=False)
MEDIA = Field("media")
TARGET = Field("target")
FILTERS = Field("filters", required=False)
HOME_COUNT = Field("int", min=1, max_setting="website.home_activities_count")
NEWS_COUNT = Field("int", min=1, max_setting="website.news_on_home")
# P-720 A (decisió 109): l'`id` del títol, perquè el menú hi porti («/#qui-som»); únic a la pàgina.
ANCHOR_FIELD = Field("anchor", required=False, max=ANCHOR_MAX)

CATALOG = {
    # Text
    "heading": {"text": text(120), "level": Field("choice", choices=(2, 3)),
                "anchor": ANCHOR_FIELD},
    "text": {"title": OPTIONAL_TITLE, "body": md(), "width": variant(*WIDTH)},
    "quote": {"text": text(400), "attribution": OPTIONAL_TITLE, "background": variant(*BACKGROUND)},
    "list": {"title": OPTIONAL_TITLE, "items": items(text(200), 1, 20),
             "style": variant("bullets", "numbers", "checks")},
    "disclosure": {"question": text(200), "answer": md()},
    "callout": {"title": OPTIONAL_TITLE, "body": md(), "tone": variant("info", "warning")},
    # Mitjans
    "image": {"media": MEDIA, "caption": OPTIONAL_TITLE, "width": variant(*WIDTH)},
    "gallery": {"media": items(MEDIA, 2, 24), "caption": OPTIONAL_TITLE,
                "columns": variant(2, 3, 4)},
    # RN-M07-27 (P-1109): sense tercers. El carrusel és un conjunt de fotos amb navegació pròpia; el
    # mapa, una foto estàtica amb un enllaç `https:` a una pàgina de mapes (mai un mapa incrustat).
    "carousel": {"media": items(MEDIA, 2, 24), "caption": OPTIONAL_TITLE},
    "map": {"media": MEDIA, "url": Field("url"), "caption": OPTIONAL_TITLE,
            "width": variant(*WIDTH)},
    "image_text": {"media": MEDIA, "title": text(), "body": md(),
                   "image_side": variant("left", "right"), "background": variant(*BACKGROUND),
                   "anchor": ANCHOR_FIELD},
    "video": {"source": Field("choice", choices=("youtube", "own")),
              "youtube_id": Field("youtube", required=False),
              "video": Field("ref", required=False), "title": text(),
              "thumbnail": Field("media", required=False), "width": variant(*WIDTH)},
    "file": {"file": Field("ref"), "label": text()},
    # Disposició
    "section": {"columns": Field("columns", min=1, max=3), "background": variant(*BACKGROUND),
                "width": variant(*WIDTH)},
    "divider": {},
    "spacer": {"size": variant("small", "medium", "large")},
    # Acció
    "button": {"label": text(40), "target": TARGET, "style": variant("secondary", "primary")},
    "join_cta": {"title": text(), "body": md(), "background": variant(*BACKGROUND)},
    "newsletter": {"title": OPTIONAL_TITLE},
    "contact_form": {"title": OPTIONAL_TITLE},
    # Dades del club
    "upcoming_activities": {"title": text(), "filters": FILTERS,
                            "count": HOME_COUNT,
                            "layout": variant(*LAYOUT)},
    "featured_activities": {"title": text(), "layout": variant(*LAYOUT)},
    "past_activities": {"title": text(), "filters": FILTERS, "count": Field("int", min=1, max=12),
                        "layout": variant(*LAYOUT)},
    "recent_news": {"title": text(), "count": NEWS_COUNT,
                    "layout": variant(*LAYOUT)},
    "faq_topic": {"topic": Field("int", min=1)},  # un `FaqTopic`
    "key_figures": {"items": items({"value": text(12), "label": text(40)}, 2, 4),
                    "background": variant(*BACKGROUND)},
    "project_cards": {"items": items({"title": text(), "body": md(), "media": MEDIA,
                                      "target": TARGET}, 1, 6),
                      "columns": variant(2, 3)},
    "featured_trip": {"activity": Field("int", min=1), "title": OPTIONAL_TITLE,
                      "background": variant(*BACKGROUND)},
    # Referència a un bloc compartit (`SharedBlock`, T-M07-20a; P-688): el contingut és el seu.
    # En publicar, la versió del compartit queda fixada a la referència (`version`).
    "shared": {"shared": Field("int", min=1), "version": Field("int", min=1, required=False)},
}  # fmt: skip
COMMON = {"kind", "hidden", "framing"}
# RN-M07-28 (ENC-161): `framing`, el retall i el punt central de cada foto del bloc, en % de la foto
# sencera: {clau: {"crop": "x-y-amplada-alçada", "focal": "x-y"}}. És del bloc, no de la foto: les
# altres pàgines on surt no canvien.
_NUMBER = "(0|[1-9][0-9]{0,2})"
CROP = re.compile("-".join([_NUMBER] * 4))
FOCAL = re.compile("-".join([_NUMBER] * 2))
CROP_MIN = 10  # límit tècnic: un retall més petit surt borrós
FRAMED_MAX = 24  # les fotos que hi caben a una galeria
EMPTY = (None, "", [], {})
YOUTUBE_ID = re.compile(r"[A-Za-z0-9_-]{11}")
INTERNAL_PATH = re.compile(r"/(?:[a-z0-9-]+/)*")
ANCHOR = re.compile(r"[a-z0-9-]+")
# Límit tècnic: els `id` fixos de les plantilles on es pinten els blocs (`base.html`,
# `website/page.html` i la vista prèvia); una àncora igual repetiria l'`id`.
RESERVED_ANCHORS = frozenset({"contingut", "titol-pagina"})
# Una foto d'activitat del 02 en un camp de foto (T-M07-30, RN-M07-22): la referència, mai una
# còpia, perquè si es retira o se'n retira el consentiment deixa de sortir.
ACTIVITY_PHOTO = re.compile(r"activitat-([1-9][0-9]{0,17})")


def activity_photo(value) -> int | None:
    """El número de la foto d'activitat d'un camp de foto, o `None` si és de la biblioteca."""
    match = ACTIVITY_PHOTO.fullmatch(value) if isinstance(value, str) else None
    return int(match[1]) if match else None


def crop_box(value) -> tuple | None:
    """(x, y, amplada, alçada) d'un retall, o `None` si no ho és o surt de la foto."""
    match = CROP.fullmatch(value) if isinstance(value, str) else None
    box = tuple(int(n) for n in match.groups()) if match else (0, 0, 0, 0)
    fits = box[0] + box[2] <= 100 and box[1] + box[3] <= 100
    return box if fits and min(box[2:]) >= CROP_MIN else None


def focal_point(value) -> tuple | None:
    match = FOCAL.fullmatch(value) if isinstance(value, str) else None
    point = tuple(int(n) for n in match.groups()) if match else (101,)
    return point if max(point) <= 100 else None


_https = URLValidator(schemes=["https"])


class _Bad(Exception):
    """Un valor fora d'esquema; el converteix en `ValidationError` qui sap de quin bloc és."""


def _check_https(value) -> None:
    if not isinstance(value, str):
        raise _Bad
    try:
        _https(value)
    except ValidationError:
        raise _Bad from None


def _check_target(value) -> None:
    if isinstance(value, str) and INTERNAL_PATH.fullmatch(value):
        return
    _check_https(value)


def _check(field: Field, value, publishing: bool) -> None:
    """Valor present (no buit) d'un camp. `_Bad` si és fora d'esquema."""
    t = field.type
    if t in ("text", "md"):
        if not isinstance(value, str) or len(value) > field.max:
            raise _Bad
    elif t == "choice":
        if not any(value == c and type(value) is type(c) for c in field.choices):
            raise _Bad
    elif t == "int":
        top = business_settings.get(field.max_setting) if field.max_setting else field.max
        if type(value) is not int or value < field.min or (top is not None and value > top):
            raise _Bad
    elif t == "media" and activity_photo(value):
        return
    elif t in ("media", "ref"):
        try:
            canonical = str(uuid.UUID(value)) == value  # la forma que busca `media._is_published`
        except (TypeError, ValueError, AttributeError):
            raise _Bad from None
        if not canonical:
            raise _Bad
    elif t == "youtube":
        if not isinstance(value, str) or not YOUTUBE_ID.fullmatch(value):
            raise _Bad
    elif t == "target":
        _check_target(value)
    elif t == "url":  # només `https:` (RN-M07-27): una pàgina de mapes pública, mai interna
        _check_https(value)
    elif t == "anchor":
        if not isinstance(value, str) or len(value) > field.max or not ANCHOR.fullmatch(value):
            raise _Bad
        if value in RESERVED_ANCHORS:
            raise _Bad
    elif t == "filters":  # `type`: curs o sortida (02); `department`: un departament de la 00
        if not isinstance(value, dict) or set(value) - {"type", "department"}:
            raise _Bad
        if value.get("type") not in (None, "") and not Activity.Kind.read(value["type"]):
            raise _Bad
        department = value.get("department")
        if department is not None and (type(department) is not int or department < 1):
            raise _Bad
    elif t == "items":
        if not isinstance(value, list) or len(value) > field.max:
            raise _Bad
        if publishing and len(value) < field.min:
            raise _Bad
        for item in value:
            if isinstance(field.item, dict):
                _check_fields(field.item, item, publishing, allowed=set())
            elif item in EMPTY:
                if publishing:
                    raise _Bad
            else:
                _check(field.item, item, publishing)
    else:  # columns: una llista buida ja és un camp buit (EMPTY)
        if not isinstance(value, list) or len(value) > field.max:
            raise _Bad
        for column, inside in enumerate(value, start=1):
            if not isinstance(inside, list):
                raise _Bad
            for number, block in enumerate(inside, start=1):
                try:
                    _check_block(block, publishing, nested=True)
                except _Bad:
                    raise _Bad(column, number) from None


def _check_fields(schema: dict, data, publishing: bool, allowed: set) -> None:
    if not isinstance(data, dict) or set(data) - set(schema) - allowed:
        raise _Bad
    for name, field in schema.items():
        value = data.get(name)
        if value in EMPTY:
            if publishing and field.required:
                raise _Bad
            continue
        _check(field, value, publishing)


def _check_framing(value) -> None:
    if not isinstance(value, dict) or len(value) > FRAMED_MAX:
        raise _Bad
    for key, frame in value.items():
        _check(MEDIA, key, False)
        if not isinstance(frame, dict) or not frame or set(frame) - {"crop", "focal"}:
            raise _Bad
        if "crop" in frame and (activity_photo(key) or not crop_box(frame["crop"])):
            raise _Bad
        if "focal" in frame and not focal_point(frame["focal"]):
            raise _Bad


def _check_block(block, publishing: bool, nested: bool) -> None:
    kind = block.get("kind") if isinstance(block, dict) else None
    if kind not in CATALOG:
        raise _Bad
    if nested and kind == "section":
        raise ValidationError(nested_error())
    if not isinstance(block.get("hidden", False), bool):
        raise _Bad
    _check_fields(CATALOG[kind], block, publishing, allowed=COMMON)
    if "framing" in block:
        _check_framing(block["framing"])
    if kind == "video" and publishing:
        needed = "youtube_id" if block.get("source") == "youtube" else "video"
        if block.get(needed) in EMPTY:
            raise _Bad


def nested_error() -> str:
    return _("Una secció amb columnes no pot anar dins d'una columna.")


def _validate(blocks, publishing: bool) -> None:
    if not isinstance(blocks, list):
        raise ValidationError(_("Els blocs han de ser una llista."))
    for number, block in enumerate(blocks, start=1):
        try:
            _check_block(block, publishing, nested=False)
        except _Bad as bad:
            text = _("El bloc %(n)s no és com el seu tipus demana (camp, variant o límit).")
            values = {"n": number}
            if bad.args:  # és d'un bloc de dins d'una columna
                text = _("El bloc %(inner)s de la columna %(column)s del bloc %(n)s no és com el "
                         "seu tipus demana (camp, variant o límit).")  # fmt: skip
                values |= {"column": bad.args[0], "inner": bad.args[1]}
            raise ValidationError(text % values) from None


def _check_anchors(blocks) -> None:
    seen = set()
    for block in walk(blocks):
        anchor = block.get("anchor")
        if anchor in seen:
            raise ValidationError(
                _("L'àncora «%(anchor)s» ja la porta un altre bloc d'aquesta pàgina: "
                  "cada àncora ha de ser única.") % {"anchor": anchor}
            )  # fmt: skip
        if anchor:
            seen.add(anchor)


def validate(blocks, *, publishing: bool) -> None:
    """RN-M07-15 i CA-M07-23: `ValidationError` si cal rebutjar-los; qui desa no desa res."""
    _validate(blocks, publishing)
    _check_anchors(blocks)


def walk_places(blocks, *, public_only: bool = False):
    """(lloc, bloc) de tots els blocs, en l'ordre de lectura, també els de dins de les seccions
    (ENC-162). El lloc és `(2,)`, el tercer bloc de la pàgina, o `(2, 1, 0)`, el primer bloc de la
    segona columna d'aquell. `public_only`: sense els amagats."""
    for index, block in enumerate(blocks):
        if public_only and block.get("hidden"):
            continue
        yield (index,), block
        if block.get("kind") == "section":
            for number, column in enumerate(block.get("columns") or []):
                for place, inner in walk_places(column, public_only=public_only):
                    yield (index, number, *place), inner


def walk(blocks, *, public_only: bool = False):
    """Els blocs de `walk_places`, sense el lloc."""
    return (block for _place, block in walk_places(blocks, public_only=public_only))


def without_anchors(blocks) -> list:
    """Una còpia sense cap àncora, també dins de les seccions: «Duplica» i inserir un patró no
    poden repetir una àncora a la pàgina."""
    blocks = copy.deepcopy(blocks)
    for block in walk(blocks):
        block.pop("anchor", None)
    return blocks


# Llista inicial de M07-6 → catàleg de la 106 (l'addenda: «la T-M07-04 en fa la migració»).
def _upgrade(block):
    if not isinstance(block, dict):
        return block
    kind = block.get("kind")
    if kind == "text" and "text" in block:
        new = {k: v for k, v in block.items() if k != "text"}
        return {**new, "body": block["text"]}
    if kind == "activities":
        new = {"kind": "upcoming_activities", "title": _("Properes activitats"),
               "count": business_settings.get("website.home_activities_count")}  # fmt: skip
        return {**new, **({"filters": block["filters"]} if block.get("filters") else {})}
    if kind == "news":
        count = business_settings.get("website.news_on_home")
        return {"kind": "recent_news", "title": _("Notícies"), "count": count}
    if kind == "faq":
        return {"kind": "faq_topic", "topic": block.get("topic")}
    if kind == "join_button":
        return {"kind": "join_cta", "title": _("Fes-te soci"), "body": _("Uneix-te al C.R.I.S.")}
    return block


def upgrade_all(blocks) -> list:
    return [_upgrade(block) for block in blocks]


# RN-M07-10: negreta, cursiva, enllaç, llistes i títols 2 i 3; HTML desactivat.
_md = MarkdownIt("zero", {"html": False}).enable(
    ["emphasis", "link", "list", "heading", "escape", "newline"]
)


def _allowed_link(url: str) -> bool:
    """Un enllaç amb un altre esquema no es fa: es queda com a text."""
    if url.lower().startswith(("https:", "mailto:", "tel:")):
        return True
    return url.startswith("/") and not url.startswith("//")


def _clamp_headings(state) -> None:
    """L'`h1` és el títol de la pàgina: `#` es pinta com a `h2` i `####` o més com a `h3`."""
    for token in state.tokens:
        if token.type in ("heading_open", "heading_close"):
            token.tag = "h2" if token.tag == "h1" else min(token.tag, "h3")


_md.validateLink = _allowed_link
_md.core.ruler.push("clamp_headings", _clamp_headings)


def render_markdown(text: str, *, source: bool = False) -> str:
    """HTML segur: markdown-it n'escapa tot el text i només en fa les etiquetes permeses. `source`
    (la vista prèvia de l'editor, ENC-159): cada paràgraf, títol o llista porta a `data-md` el seu
    Markdown, perquè en escriure sobre la pàgina el que no es toca es torni a desar igual."""
    if not source:
        return mark_safe(_md.render(text or ""))  # noqa: S308
    lines = re.findall(r"[^\n]*\n|[^\n]+", re.sub(r"\r\n?", "\n", text or ""))
    tokens = _md.parse("".join(lines))
    tops = [token for token in tokens if token.level == 0 and token.map]
    starts = [0, *(token.map[0] for token in tops[1:]), len(lines)]
    for token, start, end in zip(tops, starts, starts[1:], strict=False):
        token.attrSet("data-md", "".join(lines[start:end]))
    return mark_safe(_md.renderer.render(tokens, _md.options, {}))  # noqa: S308


def markdown_links(text) -> list[tuple[str, str]]:
    """(adreça, text) dels enllaços d'un camp «md», tal com la web els pinta."""
    found, opened = [], None
    for token in _md.parse(text) if "](" in (text or "") else ():
        for child in token.children or []:
            if child.type == "link_open":
                opened = (child.attrGet("href"), [])
            elif child.type == "link_close":
                found.append((opened[0], "".join(opened[1])))
                opened = None
            elif opened:
                opened[1].append(" " if child.type.endswith("break") else child.content)
    return found


def links(block) -> list[tuple[str, str, str]]:
    """(camp, adreça, text) dels enllaços d'un bloc, sense els de dins de les seves columnes
    (ENC-176). El camp, com al formulari (`items_0_target`), només el porten els botons i les
    targetes, també si encara no tenen adreça: els altres enllaços s'escriuen."""
    found = []

    def read(schema, data, prefix, label):
        for name, field in schema.items():
            value = data.get(name)
            if field.type == "target":
                found.append((prefix + name, value or "", label))
            elif field.type == "url" and value:
                found.append(("", value, label))
            elif field.type == "md":
                found.extend(("", url, text) for url, text in markdown_links(value))
            elif field.type == "items" and isinstance(field.item, dict):
                for n, item in enumerate(value or []):
                    read(field.item, item, f"{name}_{n}_", item.get("title") or "")

    title = block.get("label") or block.get("title") or ""
    read(CATALOG[block["kind"]], block, "", title)
    if block["kind"] == "join_cta":
        found.append(("", reverse("members:join"), title))
    return found
