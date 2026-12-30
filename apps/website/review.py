"""Revisor de qualitat abans de publicar (T-M07-25, decisió 106). Només avisos, mai bloquejos: el
que impedeix publicar ho decideix `blocks.validate` (RN-M07-15). Mira el text alternatiu de les
fotos, l'ordre dels títols, els enllaços interns, les seccions buides, els blocs a mig fer, les
llargades per compartir (RN-M07-13) i que hi hagi un sol botó principal a la pàgina (D19)."""

import re
import uuid

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from apps.activities import public as activities

from . import blocks as catalog
from . import editor, media, pages, render
from .editor_forms import KINDS
from .models import MediaAsset, Page, Redirect
from .routes import route_taken

MD_LINK = re.compile(r"\]\((/[^)\s]*)\)")
PRIMARY = {"join_cta"}  # la crida de la plantilla Captació es pinta com a botó principal


def _internal_links(blocks) -> list[str]:
    links = []
    for block in blocks:
        for value in [block.get("target")] + [i.get("target") for i in block.get("items") or []
                                              if isinstance(i, dict)]:  # fmt: skip
            if isinstance(value, str) and value.startswith("/"):
                links.append(value)
        for name, field in catalog.CATALOG[block["kind"]].items():
            if field.type == "md":
                links += MD_LINK.findall(block.get(name) or "")
    return links


def _broken(path: str) -> bool:
    """Una pàgina interna que no és cap pàgina publicada (ni la seva adreça antiga) ni cap pantalla
    de la plataforma."""
    first = path.strip("/").split("/")[0]
    if not first or route_taken(first):
        return False
    live = Page.Status.PUBLISHED
    return not (
        Page.objects.filter(slug=first, status=live).exists()
        or Redirect.objects.filter(from_path=f"/{first}/", page__status=live).exists()
    )


def located(page, blocks) -> list[tuple[str, int | str | None]]:
    """Cada avís amb el lloc del bloc on és (ENC-158: l'avís hi porta; ENC-162: «2.1.0» dins d'una
    columna), o `None` si és de tota la pàgina."""
    blocks = catalog.upgrade_all(blocks)
    # Cada bloc que es veurà, també els de dins d'una secció, amb el seu lloc.
    inside = [(b, editor.place_name(at)) for at, b in catalog.walk_places(blocks, public_only=True)]
    visible = [b for b, _index in inside]

    def first(wanted) -> int | str | None:
        return next((i for b, i in inside if wanted(b)), None)

    def with_photo(found: set) -> int | str | None:
        return first(lambda b: b["kind"] != "section" and found & set(media.block_media_keys([b])))

    warnings = []
    try:
        catalog.validate(blocks, publishing=True)
    except ValidationError as error:
        failing = [at for at, b in catalog.walk_places(blocks) if not _publishable(b)]
        # D'una secció, el bloc de dins que falla; cap, si el problema és de tota la pàgina.
        within = [at for at in failing if len(at) > 1 and at[0] == failing[0][0]]
        bad = editor.place_name((within or failing)[0]) if failing else None
        warnings += [(_("%(problem)s Així no es podrà publicar.") % {"problem": m}, bad)
                     for m in error.messages]  # fmt: skip
    off = {}
    for block, index in inside:
        if render.switched_off(block):
            off.setdefault(str(KINDS[block["kind"]]), index)
    for name in sorted(off):
        warnings.append((
            _("El bloc «%(name)s» no surt a la web: el seu interruptor és apagat a «Ajustos».")
            % {"name": name},
            off[name],
        ))  # fmt: skip
    keys = set(media.block_media_keys(blocks, public_only=True))
    gone = {k for k in keys if catalog.activity_photo(k)
            and activities.publishable_photo(catalog.activity_photo(k)) is None}  # fmt: skip
    keys = {k for k in keys if not catalog.activity_photo(k)}  # T-M07-30
    assets = MediaAsset.objects.filter(key__in=[uuid.UUID(k) for k in keys])
    good = {a.key for a in assets if a.alt_text.strip()}
    without = {k for k in keys if uuid.UUID(k) not in good}
    if without:
        warning = _("Alguna foto no té text alternatiu o ja no és a la biblioteca.")
        warnings.append((warning, with_photo(without)))
    if gone:
        warnings.append((_("Alguna foto d'activitat ja no es pot publicar."), with_photo(gone)))
    levels = [b.get("level") for b in visible if b["kind"] == "heading"]
    if levels and levels[0] == 3:
        warnings.append((_("Hi ha un títol de nivell 3 abans de cap títol de nivell 2."),
                         first(lambda b: b["kind"] == "heading")))  # fmt: skip
    for path in sorted({p for p in _internal_links(visible) if _broken(p)}):
        warnings.append((
            _("L'enllaç «%(path)s» no porta a cap pàgina publicada.") % {"path": path},
            first(lambda b, path=path: path in _internal_links([b])),
        ))  # fmt: skip
    for block, index in inside:
        if block["kind"] == "section" and not any(
            not b.get("hidden") for column in block.get("columns") or [] for b in column
        ):
            warnings.append((_("Hi ha una secció buida."), index))
    primary = [i for b, i in inside if b["kind"] in PRIMARY or b.get("style") == "primary"]
    if len(primary) > 1:
        warning = _("Hi ha més d'un botó principal a la pàgina; deixa'n només un.")
        warnings.append((warning, primary[1]))
    return warnings + [(warning, None) for warning in pages.share_warnings(page)]


def _publishable(block) -> bool:
    try:
        catalog.validate([block], publishing=True)
    except ValidationError:
        return False
    return True


def review(page, blocks) -> list[str]:
    return [warning for warning, _index in located(page, blocks)]
