"""Les pàgines de la web del conjunt «any» (docs/guies/dades-demo-any-web.md, 14.6 a 14.9): blocs,
versions, patrons, blocs compartits, programació, menú, capçalera i peu. El pla el crida
`demo_year.plan`."""

import datetime
import re

from django.utils import timezone

from apps.core import demo_images, demo_year

from . import editor, library, menus, page_editors, page_templates, pages, schedule
from .editor_forms import KINDS
from .models import MapLayout, Menu, MenuItem, Page, ScheduledAction, SharedBlock

EDITOR = "comunicacio-demo"
KIND_OF = {str(label): kind for kind, label in KINDS.items()}
# El camp on va «Títol» i «Text» de 14.7, si no és `title` i `body`.
TITLE_FIELD = {
    "heading": "text", "quote": "attribution", "disclosure": "question", "button": "label",
    "file": "label", "image": "caption", "gallery": "caption", "carousel": "caption",
    "map": "caption",
}  # fmt: skip
TEXT_FIELD = {"quote": "text", "disclosure": "answer"}


def plan(year):
    for row in demo_year.table("14.8"):
        year.at(row["Data"], row["Hora"], ACTIONS[row["Fet"]], year, row)
    links, chrome, cards = demo_year.tables("14.9")
    for row in links:
        year.at(row["Data"], "18:45", add_link, year, row)
    for row in chrome:
        year.at(row["Data"], "18:50", save_chrome, year, row)
    year.at("02/12/2026", "10:00", place_cards, year, cards)


def _page(year, code):
    """«W01», o l'adreça d'una de les inicials («inici»)."""
    if re.fullmatch(r"W\d\d", code):
        return year.get("page", code)
    return Page.objects.get(slug=code)


def _actor(year, row):
    return year.get("admin", row["Qui"] or EDITOR)


# --- Blocs (14.7) -----------------------------------------------------------------------------


def _in_version(row, number):
    first, _dash, last = row["V"].partition("-")
    return int(first) <= number <= int(last or 99)


def _value(year, text):
    if re.fullmatch(r"W\d\d", text):
        return f"/{_page(year, text).slug}/"
    return int(text) if text.isdigit() else text


def _block(year, kind, row):
    block = {"kind": kind}
    title, body = row["Títol"], row["Text"].replace("<br>", "\n\n")
    photos = [str(year.get("photo", name).key) for name in row["Foto"].split(", ") if name]
    if kind == "shared":
        return block | {"shared": SharedBlock.objects.get(name=title).pk}
    if kind == "faq_topic":
        return block | {"topic": year.get("faq_topic", title).pk}
    if kind == "image" and not title:  # el peu de la il·lustració (taula 17)
        title = demo_images.get(row["Foto"]).caption
    if title:
        block[TITLE_FIELD.get(kind, "title")] = title
    if kind == "list":
        block["items"] = body.split("; ")
    elif kind == "key_figures":
        figures = [figure.split(": ", 1) for figure in body.split("; ")]
        block["items"] = [{"value": value, "label": label} for value, label in figures]
    elif body:
        block[TEXT_FIELD.get(kind, "body")] = body
    if kind in ("gallery", "carousel"):
        block["media"] = photos
    elif photos:
        block["file" if kind == "file" else "media"] = photos[0]
    for option in filter(None, row["Més"].split("; ")):
        name, _equals, value = option.partition("=")
        if name in ("crop", "focal"):  # l'enquadrament de la foto, en % (ENC-161)
            block.setdefault("framing", {}).setdefault(photos[0], {})[name] = value
        else:
            block[name] = _value(year, value)
    return block


def blocks_of(year, owner, number):
    """Els blocs de la versió `number`. Una targeta és del bloc de targetes de sobre, i un bloc amb
    columna, de la secció de sobre."""
    found = []
    for row in demo_year.table("14.7"):
        if row["Pàgina"] != owner or not _in_version(row, number):
            continue
        if row["Bloc"] == "Targeta":
            card = _block(year, "project_cards", row)
            del card["kind"]
            found[-1].setdefault("items", []).append(card)
            continue
        block = _block(year, KIND_OF[row["Bloc"]], row)
        if not row["Columna"]:
            found.append(block)
            continue
        columns = found[-1].setdefault("columns", [])
        while len(columns) < int(row["Columna"]):
            columns.append([])
        columns[-1].append(block)
    return found


# --- La vida de les pàgines (14.8) -------------------------------------------------------------


def create_page(year, row, blocks=None):
    spec = next(r for r in demo_year.table("14.6") if r["Codi"] == row["Pàgina"])
    templates = {str(label): value for value, label in Page.Template.choices}
    page, _warnings = pages.save_page(
        # «medi-ambient» ja hi és, buida, des de la migració 0002.
        Page.objects.filter(slug=spec["Adreça"]).first(),
        actor=_actor(year, row), slug=spec["Adreça"], title=spec["Títol"],
        template=templates[spec["Plantilla"]], share_description=spec["Descripció per compartir"],
    )  # fmt: skip
    year.put("page", spec["Codi"], page)
    look = {}
    for name, label in zip(pages.LOOK, spec["Aspecte"].split(", "), strict=True):
        choices = Page._meta.get_field(name).choices
        look[name] = next(value for value, text in choices if str(text) == label)
    if blocks is None:
        blocks = page_templates.example(page.template)
    pages.save_draft(page, blocks, _actor(year, row), look)
    return page


def save_blocks(year, row):
    """Desa la versió de 14.7 que diu el detall. Torna la pàgina."""
    owner, number = row["Pàgina"], int(row["Detall"].split(":")[0])
    blocks, actor = blocks_of(year, owner, number), _actor(year, row)
    kind, _colon, name = owner.partition(": ")
    if kind == "Patró":
        return library.save_pattern(name, blocks, actor)
    if kind == "Compartit":
        shared = SharedBlock.objects.filter(name=name).first() or name
        return library.save_shared(shared, blocks[0], actor)
    if ("page", owner) not in year._refs and owner.startswith("W"):
        return create_page(year, row, blocks)
    page = _page(year, owner)
    if not owner.startswith("W"):  # una de les inicials: els nous, darrere del primer
        old = pages.draft_state(page)[0]
        blocks = [*old[:1], *blocks, *old[1:]]
    pages.save_draft(page, blocks, actor)
    return page


def publish(year, row):
    page = save_blocks(year, row)
    note = row["Detall"].partition(": ")[2]
    pages.publish_draft(page, _actor(year, row), note[:1].upper() + note[1:])


def change_address(year, row):
    pages.save_page(_page(year, row["Pàgina"]), actor=_actor(year, row), slug=row["Detall"])


def schedule_page(year, row):
    what, day, hour = re.match(r"(Publicar|Retirar) el (\S+) a les (\S+)", row["Detall"]).groups()
    action = ScheduledAction.Action.PUBLISH if what == "Publicar" else ScheduledAction.Action.RETIRE
    day = year.day(day)
    moment = datetime.datetime.combine(day, datetime.time.fromisoformat(hour))
    page = _page(year, row["Pàgina"])
    schedule.schedule(page, action, timezone.make_aware(moment), _actor(year, row))
    if day <= year.today:
        year.at(day, hour, schedule.run_due)


def cancel_schedule(year, row):
    page = _page(year, row["Pàgina"])
    pending = ScheduledAction.objects.get(page=page, status=ScheduledAction.Status.PENDING)
    schedule.cancel(pending, _actor(year, row))


def revert(year, row):
    version = _page(year, row["Pàgina"]).versions.get(number=row["Detall"])
    pages.revert_to(version, _actor(year, row))


def retire(year, row):
    pages.retire_page(_page(year, row["Pàgina"]), _actor(year, row))


def recover(year, row):
    pages.recover_page(_page(year, row["Pàgina"]), _actor(year, row))


def assign(year, row):
    login, _colon, note = row["Detall"].partition(": ")
    page_editors.assign(
        _page(year, row["Pàgina"]), year.get("admin", login), by=_actor(year, row), note=note
    )


def open_editor(year, row):
    editor.touch(_page(year, row["Pàgina"]), _actor(year, row))


ACTIONS = {
    "Crea": create_page, "Desa": save_blocks, "Publica": publish, "Adreça": change_address,
    "Programa": schedule_page, "Anul·la": cancel_schedule, "Torna": revert, "Retira": retire,
    "Recupera": recover, "Assigna": assign, "Obre": open_editor,
}  # fmt: skip


# --- Menú, capçalera i peu (14.9) ---------------------------------------------------------------


def add_link(year, row):
    menu = Menu.objects.get(code=menus.MAIN if row["Menú"] == "Principal" else menus.FOOTER)
    is_page = re.fullmatch(r"W\d\d", row["Destí"])
    target = {"page": _page(year, row["Destí"])} if is_page else {"url": row["Destí"]}
    parent = row["Dins de"] and MenuItem.objects.get(menu=menu, label=row["Dins de"])
    menus.save_item(
        None, actor=year.get("admin", EDITOR), menu=menu, parent=parent or None,
        label=row["Text"], order=int(row["Ordre"]), **target,
    )  # fmt: skip


def save_chrome(year, row):
    menus.save_chrome(
        actor=year.get("admin", EDITOR), header_text=row["Capçalera"], footer_text=row["Peu"],
        note=row["Nota"],
    )  # fmt: skip


def place_cards(year, rows):
    """Una preferència de pantalla: l'app la desa des de la vista del mapa, sense cap servei."""
    positions = {
        f"pagina-{_page(year, row['Pàgina']).pk}": [int(n) for n in row["Posició"].split(", ")]
        for row in rows
    }
    MapLayout.objects.create(account=year.get("admin", EDITOR), positions=positions)
