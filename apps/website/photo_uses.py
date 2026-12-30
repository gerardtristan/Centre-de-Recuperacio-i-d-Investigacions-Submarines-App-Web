"""On es fa servir cada foto de la biblioteca (ENC-178; RN-M07-29): pàgines, blocs compartits,
patrons, notícies, tutorials i activitats. Només informa: si una foto surt a la web ho
decideix `media`."""

from dataclasses import dataclass

from django.urls import reverse
from django.utils.translation import gettext as _

from apps.activities import photo_folders
from apps.activities import public as activities
from apps.activities.permissions import MANAGE
from apps.core.permissions import has_perm

from . import blocks as catalog
from . import help as faq
from . import media, news, pages
from .models import (
    ActivityPhoto,
    NewsItem,
    PageDraft,
    PageVersion,
    PatternVersion,
    SharedBlockVersion,
    Tutorial,
)


@dataclass(frozen=True)
class Use:
    label: str
    url: str = ""  # buit si el compte no hi pot entrar
    public: bool = False  # és al que hi ha publicat


def uses(refs, account) -> dict[str, list[Use]]:
    """On es fa servir cada foto (la clau de la biblioteca o `activitat-<n>`), en un nombre fix de
    consultes. El nom d'una cosa que no és publicada, només a qui la pot obrir.

    shortcut: llegeix els blocs de totes les pàgines, prou de pressa amb uns centenars; amb més,
    caldrà desar-ne un índex."""
    found = {ref: [] for ref in refs}
    if not found:
        return found

    def add(keys, kind, name, url="", *, allowed, public=False):
        named = _("%(kind)s «%(name)s»") % {"kind": kind, "name": name}
        use = Use(named if allowed or public else kind, url if allowed else "", public)
        for key in found.keys() & keys:
            found[key].append(use)

    contents = SharedBlockVersion.objects.select_related("shared").order_by("number")
    shared = {(v.shared_id, v.number): v for v in contents}
    latest = {shared_id: version for (shared_id, _number), version in shared.items()}

    def keys_of(blocks, *, pinned=False, public_only=False) -> set:
        blocks = catalog.upgrade_all(blocks)
        keys = set(media.block_media_keys(blocks, public_only=public_only))
        for block in catalog.walk(blocks, public_only=public_only):
            if block["kind"] == "shared":
                ref = block.get("shared")
                version = shared.get((ref, block.get("version"))) if pinned else None
                version = version or latest.get(ref)
                if version:
                    keys |= set(media.block_media_keys([version.block], public_only=public_only))
        return keys

    drafts = {d.page_id: d for d in PageDraft.objects.select_related("page")}
    versions = {v.page_id: v for v in PageVersion.objects.order_by("page_id", "-number")
                .distinct("page_id").select_related("page")}  # fmt: skip
    editable = set(pages.editable(account).values_list("pk", flat=True))
    for pk in sorted(drafts.keys() | versions.keys()):
        draft, version = drafts.get(pk), versions.get(pk)
        page = (draft or version).page
        shown = set()
        if version and page.status == page.Status.PUBLISHED:
            shown = keys_of(version.blocks, pinned=True, public_only=True)
        saved = keys_of(draft.blocks) if draft else set()
        saved |= keys_of(version.blocks, pinned=True) if version else set()
        place = (_("Pàgina"), page.title, reverse("administration:website_page_editor", args=[pk]))
        add(shown, *place, allowed=pk in editable, public=True)
        add(saved - shown, *place, allowed=pk in editable)

    editor = bool(editable)
    for version in latest.values():
        add(keys_of([version.block]), _("Bloc compartit"), version.shared.name, allowed=editor)
    patterns = PatternVersion.objects.order_by("pattern_id", "-number").distinct("pattern_id")
    for version in patterns.select_related("pattern"):
        add(keys_of(version.blocks), _("Patró"), version.pattern.name, allowed=editor)

    own = (
        (_("Notícia"), NewsItem.objects.exclude(status=NewsItem.Status.RETIRED), news.PERMISSION,
         "administration:website_news_edit"),
        (_("Tutorial"), Tutorial.objects.all(), faq.PERMISSION,
         "administration:website_tutorial_edit"),
    )  # fmt: skip
    own_keys = [ref for ref in found if not catalog.activity_photo(ref)]
    for kind, items, code, route in own:
        allowed = has_perm(account, code, write=True)
        for item in items.filter(image__key__in=own_keys).select_related("image"):
            public = getattr(item, "published", getattr(item, "status", "") == "published")
            add({str(item.image.key)}, kind, item.title, reverse(route, args=[item.pk]),
                allowed=allowed, public=public)  # fmt: skip
    rows = ActivityPhoto.objects.filter(photo__key__in=own_keys)
    placed = dict(rows.values_list("activity_ref", "photo__key"))
    if placed:
        shown, allowed = activities.on_web(placed), has_perm(account, MANAGE, write=True)
        for pk, title in photo_folders.titles(placed).items():
            address = reverse("administration:activity_detail", args=[pk])
            add({str(placed[pk])}, _("Activitat"), title, address, allowed=allowed,
                public=pk in shown)  # fmt: skip
    return found
