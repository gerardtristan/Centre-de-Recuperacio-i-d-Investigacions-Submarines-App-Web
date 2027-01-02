"""Pàgines, versions i blocs (T-M07-04; P-M07-A, RN-M07-03, 13 i 14; CA-M07-03, 19 i 22).

- `save_page(page, actor, **fields)`: desa les dades de la pàgina (plantilla i adreça
  de llistes tancades o lliures, CA-M07-19) i torna els avisos de compartir (RN-M07-13).
- `save_draft(page, blocks, actor)`: l'únic esborrany de la pàgina (RN-M07-16).
- `publish_page(page, blocks, actor, note)`: versió nova; el públic veu aquesta (RN-M07-03).
- L'aspecte (`LOOK`, ENC-177) s'edita a l'esborrany i, en publicar, passa a la versió i a `Page`,
  que és el que veu el públic. `draft_look(page)`: el que s'edita.
- `revert_to(version, actor)`: publica una còpia d'una versió anterior (amb els tipus antics
  traduïts al catàleg de la 106, `blocks.upgrade_all`).
- `validate_blocks(blocks, publishing=...)`: l'esquema de cada tipus (`blocks.CATALOG`).

Editar l'esborrany demana WP1a (`website.pages`, «Sí»); publicar, retirar, recuperar i tornar a
una versió, WP1b (`website.publish`, T-M07-26). Amb `website.review_flow_enabled` encès
(RN-M07-24), només es publica un esborrany enviat a revisió (`request_review`) i sense canvis des
de llavors; apagat (d'inici), qui té WP1b publica directament.

Abast «per pàgina» (`own_pages`, T-M07-26b, CA-M07-29): WP1a i WP1b només sobre les pàgines
assignades (`PageEditor`); una altra és «no trobat». El que no és d'una pàgina (crear-ne una, les
destacades, els blocs compartits) demana l'abast «Sí».
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Max, Q
from django.http import Http404
from django.utils.text import capfirst
from django.utils.translation import gettext as _

from apps.core import audit, business_settings
from apps.core.permission_catalog import SCOPE_ALL
from apps.core.permissions import has_perm, scope_for

from . import blocks as catalog
from . import media
from .models import Page, PageDraft, PageEditor, PageVersion, Redirect, ScheduledAction

PERMISSION = "website.pages"  # WP1a
PUBLISH_PERMISSION = "website.publish"  # WP1b (T-M07-26)
REVIEW_FLOW = "website.review_flow_enabled"
ACTION_REVIEW_REQUESTED = "website.page_review_requested"
ACTION_PUBLISHED = "website.page_published"
ACTION_RETIRED = "website.page_retired"
ACTION_RECOVERED = "website.page_recovered"
ACTION_DETAILS = "website.page_details_changed"  # títol o adreça (ENC-030)

SHARE_TITLE_MAX = 60
SHARE_DESCRIPTION_MAX = 150

EDITABLE_FIELDS = {
    "slug", "title", "template", "menu_order", "in_menu", "share_title", "share_description",
}  # fmt: skip
LOOK = ("accent", "font_pair", "corners")


def assigned(account, page) -> bool:
    """La comprovació de l'abast `own_pages` (registrada a `WebsiteConfig.ready`)."""
    return isinstance(page, Page) and PageEditor.objects.filter(account=account, page=page).exists()


def allowed(actor, code: str, page: Page | None = None) -> bool:
    """Amb `page`, dins de l'abast; sense, només amb l'abast «Sí» (T-M07-26b)."""
    if page is None:
        return scope_for(actor, code) == SCOPE_ALL
    return has_perm(actor, code, page, write=True)


def require(actor, page: Page | None = None):
    if not allowed(actor, PERMISSION, page):
        raise Http404


def require_publish(actor, page: Page | None = None):
    if not allowed(actor, PUBLISH_PERMISSION, page):
        raise Http404


def can_publish(actor, page: Page | None = None) -> bool:
    return allowed(actor, PUBLISH_PERMISSION, page)


def editable(actor, code=PERMISSION):
    """Les pàgines que el compte pot editar (WP1a) o, amb WP1b, publicar: totes o les assignades."""
    if allowed(actor, code):
        return Page.objects.all()
    if scope_for(actor, code) is None:
        return Page.objects.none()
    mine = PageEditor.objects.filter(account=actor).values("page")
    return Page.objects.filter(pk__in=mine)


def review_flow() -> bool:
    return business_settings.get(REVIEW_FLOW)


def _sent_to_review():
    return PageDraft.objects.filter(review_revision=F("revision"))


def in_review(page: Page) -> bool:
    """L'esborrany s'ha enviat a revisió i ningú no l'ha canviat des de llavors."""
    return _sent_to_review().filter(page=page).exists()


def sent_to_review(actor):
    """Les pàgines de la llista del compte que són `in_review` (ENC-029), per a la marca. Cap amb el
    flux de revisió apagat: la marca no voldria dir res."""
    if not review_flow():
        return Page.objects.none()
    return editable(actor).filter(pk__in=_sent_to_review().values("page"))


def to_review(actor):
    """Les de `sent_to_review` que el compte pot publicar (WP1b): les que li toca revisar."""
    return sent_to_review(actor).filter(pk__in=editable(actor, PUBLISH_PERMISSION))


def to_review_count(account) -> int:
    """Cua de feina de l'Inici (ENC-029): les files de «Pàgines» amb el filtre «Per revisar».
    Sense WP1a, que és el de la llista, o sense WP1b, 0."""
    return to_review(account).count()


def unpublished(listed) -> set[int]:
    """De `listed`, les pàgines «amb canvis sense publicar»: l'esborrany (que es queda en publicar)
    no és l'última versió, o el seu aspecte no és el que veu el públic. Es compara tal com es
    publicaria: amb la versió vigent de cada bloc compartit."""
    from .library import pin

    drafts = {d.page_id: d for d in PageDraft.objects.all()}
    pinned = iter(pin([block for d in drafts.values() for block in d.blocks], repin=True))
    ready = {pk: [next(pinned) for _block in d.blocks] for pk, d in drafts.items()}
    latest = PageVersion.objects.order_by("page_id", "-number").distinct("page_id")
    published = {v.page_id: catalog.upgrade_all(v.blocks) for v in latest}

    def pending(page) -> bool:
        draft, look = drafts.get(page.pk), page_look(page)
        return draft is not None and (
            ready[page.pk] != published.get(page.pk) or {**look, **draft.look} != look
        )

    return {page.pk for page in listed if pending(page)}


def drafts(actor):
    """Les pàgines que el compte pot editar i que tenen feina sense publicar (MAN-91): en esborrany
    o publicades amb canvis. Una de retirada, no: hi és perquè algú la va treure. Una amb la
    publicació programada, tampoc: ja surt a `scheduled`."""
    alive = editable(actor).exclude(status=Page.Status.RETIRED).exclude(pk__in=scheduled(actor))
    return alive.filter(Q(status=Page.Status.DRAFT) | Q(pk__in=unpublished(alive)))


def scheduled(actor):
    """Les pàgines que el compte pot editar amb una publicació programada i encara no feta."""
    waiting = ScheduledAction.objects.filter(
        action=ScheduledAction.Action.PUBLISH, status=ScheduledAction.Status.PENDING
    )
    return editable(actor).filter(pk__in=waiting.values("page"))


@transaction.atomic
def request_review(page: Page, actor, *, revision: int | None = None) -> PageDraft:
    """RN-M07-24: WP1a envia l'esborrany a revisió. Un canvi posterior en treu la marca."""
    require(actor, page)
    Page.objects.select_for_update().get(pk=page.pk)
    draft = PageDraft.objects.filter(page=page).first()
    if draft is None:
        raise ValidationError(_("No hi ha cap esborrany per revisar."))
    if revision is not None and revision != draft.revision:
        raise DraftConflict
    draft.review_revision, draft.review_requested_by = draft.revision, actor
    draft.save(update_fields=["review_revision", "review_requested_by"])
    audit.record(ACTION_REVIEW_REQUESTED, actor=actor, target=page, field="revision",
                 new=draft.revision)  # fmt: skip
    return draft


def share_warnings(page: Page) -> list[str]:
    """RN-M07-13: un avís, no un error."""
    warnings = []
    if len(page.share_title) > SHARE_TITLE_MAX:
        warnings.append(
            _("El títol per compartir passa de %(max)s caràcters: es pot veure tallat.")
            % {"max": SHARE_TITLE_MAX}
        )
    if len(page.share_description) > SHARE_DESCRIPTION_MAX:
        warnings.append(
            _("La descripció per compartir passa de %(max)s caràcters: es pot veure tallada.")
            % {"max": SHARE_DESCRIPTION_MAX}
        )
    return warnings


def save_page(page: Page | None, *, actor, **fields) -> tuple[Page, list[str]]:
    """Crea (`page=None`) o canvia una pàgina. Plantilla o adreça fora de la llista o
    d'una ruta existent: `ValidationError` i no es desa res (CA-M07-19). El títol i l'adreça d'una
    de publicada es veuen de seguida: demanen WP1b. Canviar-los queda al registre (ENC-030)."""
    require(actor, page)
    unknown = set(fields) - EDITABLE_FIELDS
    if unknown:
        raise ValueError(f"Camps no editables: {sorted(unknown)}")
    page = page or Page()
    with transaction.atomic():
        old = Page.objects.select_for_update().filter(pk=page.pk).first()
        if old:
            page.status = old.status  # si algú l'ha publicat o retirat mentrestant, no es desfà
            for name in LOOK:  # i el que ha publicat, tampoc
                setattr(page, name, getattr(old, name))
        for name, value in fields.items():
            setattr(page, name, value)
        changes = {n: (getattr(old, n), getattr(page, n)) for n in ("title", "slug")} if old else {}
        if page.status == Page.Status.PUBLISHED and any(a != b for a, b in changes.values()):
            require_publish(actor, page)
        page.full_clean()
        page.save()
        # RN-M07-18 (T-M07-24): l'adreça anterior d'una pàgina que ha estat publicada hi porta amb
        # una 301. Les redireccions antigues segueixen la pàgina (`Redirect.page`). La d'una altra
        # pàgina amb aquesta adreça no es toca: serveix fins que aquesta es publica (`page_view`).
        page.redirects.filter(from_path=f"/{page.slug}/").delete()
        if old and old.slug != page.slug and page.versions.exists():
            Redirect.objects.update_or_create(from_path=f"/{old.slug}/", defaults={"page": page})
        audit.record_changes(ACTION_DETAILS, actor=actor, target=page, changes=changes)
    return page, share_warnings(page)


def upload_photo(page: Page, uploaded, actor, *, author="", **details) -> media.MediaAsset:
    """RN-M07-28 (ENC-161): qui edita la pàgina (WP1a sobre aquesta) hi puja una foto, que queda
    a la biblioteca. No li dona WP3: després només en corregeix tres camps
    (`photo_library.correct`), i per això només s'admet si ja es pot publicar (P-1375 A)."""
    require(actor, page)
    details["author"] = author.strip() or media.unknown_author()
    if not media.MediaAsset(**details).publishable:
        raise ValidationError(media.NOT_PUBLISHABLE)
    return media.store(uploaded, actor=actor, allowed=media.WEB_IMAGE_TYPES, **details)


def validate_blocks(blocks, *, publishing: bool) -> None:
    """Esquema del catàleg (RN-M07-15, CA-M07-23) i, en publicar, les fotos (RN-M07-05)."""
    from .library import current_shared, resolve  # els blocs compartits (T-M07-20a)

    catalog.validate(blocks, publishing=publishing)
    # ENC-162: un bloc compartit que és una secció amb columnes tampoc no va dins d'una columna.
    inside = {b.get("shared") for place, b in catalog.walk_places(blocks) if len(place) > 1}
    if any(b["kind"] == "section" for b in current_shared(inside - {None}).values()):
        raise ValidationError(catalog.nested_error())
    if publishing:
        resolved = resolve(blocks)
        catalog.validate(resolved, publishing=True)
        check_media(resolved)


def check_media(blocks) -> None:
    """RN-M07-05: cada foto i cada PDF dels blocs (amb els compartits resolts) es pot publicar."""
    media.check_publishable(media.block_media_keys(blocks))
    media.check_publishable(media.block_file_keys(blocks), kind="file")


class DraftConflict(ValidationError):
    """Algú altre ha desat l'esborrany des que es va obrir (CA-M07-32): no es desa res."""

    def __init__(self):
        text = _("L'esborrany ha canviat mentrestant: no s'ha desat res.")
        super().__init__(text)


def draft_state(page: Page) -> tuple[list, int]:
    """Els blocs que s'editen i la seva revisió: l'esborrany o, si no n'hi ha, l'última versió
    (amb els tipus antics traduïts) amb la revisió 0."""
    draft = PageDraft.objects.filter(page=page).first()
    if draft is not None:
        return draft.blocks, draft.revision
    version = current_version(page)
    return (catalog.upgrade_all(version.blocks) if version else []), 0


def page_look(page: Page) -> dict:
    """L'aspecte que veu el públic (o el d'inici, si no s'ha publicat mai)."""
    return {name: getattr(page, name) for name in LOOK}


def draft_look(page: Page) -> dict:
    """L'aspecte que s'edita. Un esborrany d'abans de l'ENC-177 té el de la pàgina."""
    look = PageDraft.objects.filter(page_id=page.pk).values_list("look", flat=True).first()
    return {**page_look(page), **(look or {})}


def look_context(page: Page) -> dict:
    fields = [Page._meta.get_field(name) for name in LOOK]
    options = [{"name": f.name, "label": capfirst(f.verbose_name),
                "options": [{"value": v, "label": label} for v, label in f.choices]}
               for f in fields]  # fmt: skip
    return {"look": draft_look(page), "look_options": options}


def _changed_look(current: dict, look: dict | None) -> dict:
    """`current` amb el que porti `look`; un valor de fora de la llista, `ValidationError`."""
    new = {**current, **(look or {})}
    return {name: Page._meta.get_field(name).clean(new[name], None) for name in LOOK}


@transaction.atomic
def save_draft(page: Page, blocks, actor, look: dict | None = None) -> PageDraft:
    """RN-M07-16: l'únic esborrany de la pàgina, amb la validació de desar (CA-M07-23). Bloqueja
    la pàgina (dos desats alhora no es trepitgen) i puja la revisió; qui ha de comprovar que la
    pantalla estava al dia ho fa abans, amb la pàgina ja bloquejada (`editor.change`). De `look`,
    el que no hi és no canvia."""
    require(actor, page)
    validate_blocks(blocks, publishing=False)
    page = Page.objects.select_for_update().get(pk=page.pk)
    look = _changed_look(draft_look(page), look)
    media.ensure_crops(blocks)
    current = draft_state(page)[1]
    draft, _created = PageDraft.objects.update_or_create(
        page=page,
        defaults={"blocks": blocks, "look": look, "updated_by": actor, "revision": current + 1},
    )
    return draft


def current_version(page: Page) -> PageVersion | None:
    return page.versions.order_by("-number").first()


@transaction.atomic
def publish_page(
    page: Page, blocks, actor, note: str = "", look: dict | None = None
) -> PageVersion:
    """RN-M07-03: crea la versió següent i deixa la pàgina publicada. Cap versió no canvia. De
    `look`, el que no hi és es queda com el veu el públic."""
    require_publish(actor, page)
    from .library import pin  # la versió dels blocs compartits que es publica (T-M07-20a)

    catalog.validate(blocks, publishing=True)  # abans de fixar res, que sigui una llista bona
    blocks = pin(blocks)
    validate_blocks(blocks, publishing=True)
    page = Page.objects.select_for_update().get(pk=page.pk)
    look = _changed_look(page_look(page), look)
    previous = page.versions.aggregate(n=Max("number"))["n"] or 0
    version = PageVersion.objects.create(
        page=page, number=previous + 1, blocks=blocks, look=look, published_by=actor,
        note=note.strip(),
    )  # fmt: skip
    page.status = Page.Status.PUBLISHED
    for name, value in look.items():
        setattr(page, name, value)
    page.save(update_fields=["status", *LOOK])
    audit.record(
        ACTION_PUBLISHED,
        actor=actor,
        target=page,
        field="version",
        old=previous or None,
        new=version.number,
        reason=version.note,
    )
    return version


@transaction.atomic
def publish_draft(page: Page, actor, note: str = "", *, revision: int | None = None) -> PageVersion:
    """Publica el que s'edita. Amb `revision`, només si ningú no l'ha canviat des de llavors
    (`DraftConflict`). L'esborrany es queda: continua sent el que s'edita."""
    require_publish(actor, page)
    page = Page.objects.select_for_update().get(pk=page.pk)
    blocks, current = draft_state(page)
    if revision is not None and revision != current:
        raise DraftConflict
    if review_flow() and not in_review(page):
        raise ValidationError(
            _("Amb el flux de revisió, només es publica un esborrany enviat a revisió i sense "
              "canvis des de llavors.")
        )  # fmt: skip
    from .library import pin  # l'esborrany publica la versió vigent de cada compartit

    version = publish_page(page, pin(blocks, repin=True), actor, note, draft_look(page))
    # ENC-029: publicat, ja no espera cap revisió (abans la marca es quedava per sempre).
    PageDraft.objects.filter(page=page).update(review_revision=None)
    return version


@transaction.atomic
def retire_page(page: Page, actor) -> Page:
    """RN-M07-25: deixa de veure's; cap pàgina no s'esborra. Queda al registre (RN-M07-14)."""
    require_publish(actor, page)
    page = Page.objects.select_for_update().get(pk=page.pk)
    if page.status != Page.Status.PUBLISHED:
        raise ValidationError(_("Només es pot retirar una pàgina publicada."))
    page.status = Page.Status.RETIRED
    page.save(update_fields=["status"])
    audit.record(ACTION_RETIRED, actor=actor, target=page, field="status",
                 old=Page.Status.PUBLISHED, new=page.status)  # fmt: skip
    return page


@transaction.atomic
def recover_page(page: Page, actor) -> Page:
    """RN-M07-25 i CA-M07-33: torna a esborrany amb el contingut de l'última versió; el públic no
    la veu fins que es torna a publicar. Si ja hi havia un esborrany, es conserva (P-686): l'última
    versió es pot recuperar amb «Torna a aquesta versió»."""
    require_publish(actor, page)
    page = Page.objects.select_for_update().get(pk=page.pk)
    if page.status != Page.Status.RETIRED:
        raise ValidationError(_("Només es pot recuperar una pàgina retirada."))
    version = current_version(page)
    if not PageDraft.objects.filter(page=page).exists():  # un esborrany pendent no es perd
        save_draft(page, catalog.upgrade_all(version.blocks) if version else [], actor)
    page.status = Page.Status.DRAFT
    page.save(update_fields=["status"])
    audit.record(ACTION_RECOVERED, actor=actor, target=page, field="status",
                 old=Page.Status.RETIRED, new=page.status)  # fmt: skip
    return page


def revert_to(version: PageVersion, actor) -> PageVersion:
    """«Tornar a aquesta versió»: publica una còpia dels seus blocs i del seu aspecte
    (RN-M07-03); si és d'abans que l'aspecte s'hi desés, es queda el que hi ha."""
    note = _("Torna a la versió %(n)s") % {"n": version.number}
    return publish_page(version.page, catalog.upgrade_all(version.blocks), actor, note,
                        version.look)  # fmt: skip
