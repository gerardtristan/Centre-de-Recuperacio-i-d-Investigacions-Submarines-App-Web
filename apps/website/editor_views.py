"""Editor de la web a l'administració (T-M07-06a, decisió 106; `/gestio/web/pagines/`): la llista
de pàgines i l'editor de blocs d'una pàgina. Tot demana WP1 (`website.pages`, «Sí»; fa de WP1a fins
a la T-M07-26) i els serveis ho tornen a comprovar; cada canvi desa l'esborrany validat."""

import secrets

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.core import business_settings
from apps.core.permissions import has_perm, require_perm

from . import blocks as catalog
from . import editor, library, media, menus, page_editors, page_templates, pages, review, video
from . import render as renderer
from .editor_forms import KINDS, SYNONYMS, BlockForm, PhotoForm, groups, icon, summary
from .models import Page, PageDraft, PageVersion, Pattern, SharedBlock

TO_REVIEW = "per-revisar"  # ENC-029: `?estat=per-revisar`
NewPageForm = forms.modelform_factory(Page, fields=["title", "slug", "template"])
DetailsForm = forms.modelform_factory(  # ENC-030 (b)
    Page,
    fields=["title", "slug"],
    help_texts={"slug": gettext_lazy("La part final de l'adreça: minúscules, xifres i guions.")},
    error_messages={"slug": {"unique": gettext_lazy("Ja hi ha una pàgina amb aquesta adreça.")}},
)


@never_cache
@require_http_methods(["GET", "POST"])
def pages_view(request):
    require_perm(request, pages.PERMISSION, write=True)  # «Sí» o «per pàgina»
    # Crear una pàgina demana l'abast «Sí» (T-M07-26b); «per pàgina», només la llista.
    can_create = pages.allowed(request.user, pages.PERMISSION)
    form = NewPageForm(request.POST or None) if can_create else None
    if request.method == "POST" and form is None:
        raise Http404
    if request.method == "POST" and form.is_valid():
        # El formulari ja ha fet la validació del model (adreça única i sense xocar amb cap ruta).
        page, _warnings = pages.save_page(None, actor=request.user, **form.cleaned_data)
        # «Pàgina nova des d'una plantilla» (T-M07-20b): l'esborrany comença amb el seu exemple.
        pages.save_draft(page, page_templates.example(page.template), request.user)
        messages.success(request, _("Pàgina creada en esborrany."))
        return redirect("administration:website_page_editor", page.pk)
    # «Amb canvis sense publicar»: l'esborrany (que es queda en publicar) no és l'última versió, o
    # el seu aspecte no és el que veu el públic.
    drafts = {d.page_id: d for d in PageDraft.objects.all()}
    latest = PageVersion.objects.order_by("page_id", "-number").distinct("page_id")
    published = {v.page_id: catalog.upgrade_all(v.blocks) for v in latest}
    waiting = set(pages.sent_to_review(request.user).values_list("pk", flat=True))
    publishable = pages.editable(request.user, pages.PUBLISH_PERMISSION)
    can_review = pages.review_flow() and publishable.exists()
    only_review = can_review and request.GET.get("estat") == TO_REVIEW
    listed = pages.to_review(request.user) if only_review else pages.editable(request.user)

    def pending(page) -> bool:
        draft, look = drafts.get(page.pk), pages.page_look(page)
        return draft is not None and (
            draft.blocks != published.get(page.pk) or {**look, **draft.look} != look
        )

    rows = [(page, pending(page), page.pk in waiting) for page in listed]
    # T-M07-26b-2: l'enllaç a «Qui l'edita», només per a l'administrador (el servidor ho torna
    # a comprovar a la pantalla).
    can_assign = has_perm(request.user, page_editors.MANAGE)
    context = {"rows": rows, "form": form, "can_assign": can_assign,
               "can_review": can_review, "only_review": only_review}  # fmt: skip
    return render(request, "website/admin/pages.html", context)


CLIPBOARD = "website.editor.clipboard"  # el bloc copiat (ENC-158), a la sessió
# L'últim «desa el bloc» de la sessió (ENC-158): [pàgina, `base`, empremta desada, revisió (None
# si la pantalla ja no anava al dia), pintada del panell que l'ha enviat].
SAVED = "website.editor.saved"


def preview_parts(page, previous: list, blocks: list) -> list:
    """El que canvia a la vista prèvia (ENC-158): de cada bloc, el número que tenia o, si és nou o
    ha canviat, pintat. Amb `previous` buit, tots pintats."""
    parts = []
    for index, origin in enumerate(editor.origins(previous, blocks)):
        new = origin is None and renderer.render_blocks([blocks[index]], page, preview=True)
        parts.append((index, origin, new or ""))
    return parts


def _editor(request, page, *, form=None, selected=None, status=200, details=None, previous=None):
    """`previous`: els blocs que té la pantalla, per tornar-li només els que han canviat. Una
    petició d'`editor-web.js` (capçalera «X-Editor») rep els trossos, no la pàgina (ENC-158)."""
    blocks, revision = pages.draft_state(page)
    chosen = None
    try:
        selected = selected or editor.parse_place(request.GET.get("bloc", ""))
        chosen = editor.block_at(blocks, selected)
    except (ValueError, IndexError):  # cap, o un que ja no hi és
        selected = None
    partial = bool(request.headers.get("X-Editor"))
    names = dict(SharedBlock.objects.values_list("pk", "name"))
    is_shared = bool(chosen) and chosen["kind"] == "shared"
    can_share = has_perm(request.user, menus.PERMISSION, write=True)  # WP9 (P-1202)
    # D'un bloc compartit, el formulari edita el seu contingut (T-M07-20a).
    target = chosen
    if is_shared:
        target = library.current_shared([chosen.get("shared")]).get(chosen.get("shared"))
    if form is None and target and (can_share or not is_shared):
        form = BlockForm(target["kind"], block=target)
    label = f"{KINDS['shared']}: {names.get(chosen.get('shared'), '')}" if is_shared else (
        KINDS[chosen["kind"]] if chosen else "")  # fmt: skip
    destinations = []  # ENC-162: on es pot moure el bloc triat
    if chosen:
        inside = (target or chosen)["kind"] != "section"
        destinations = editor.destinations(blocks, selected, columns=inside)
    can_publish = pages.can_publish(request.user, page)
    if details is None and (can_publish or page.status != Page.Status.PUBLISHED):
        details = DetailsForm(instance=page, prefix="pagina")
    # Un formulari que torna amb errors (400) no es posa al dia: conserva la `base` i la pintada
    # amb què s'ha enviat, i el desat següent encara veu si algú altre ha canviat el bloc.
    sent = form.data if form is not None and form.is_bound else {}
    context = {
        "page": page,
        "details": details,
        "items": [
            (i, b, summary(b, names.get(b.get("shared"), "")), icon(b["kind"]))
            for i, b in enumerate(blocks)
        ],
        # ENC-162: tots els blocs en l'ordre de lectura, també els de dins de les columnes.
        "tree": [
            {
                "place": editor.place_name(at),
                "nested": len(at) > 1,
                "block": b,
                "name": summary(b, names.get(b.get("shared"), "")),
                "icon": icon(b["kind"]),
            }
            for at, b in catalog.walk_places(blocks)
        ],
        "clipboard": bool(request.session.get(CLIPBOARD)),
        "selected": editor.place_name(selected) if chosen else None,
        "can_up": bool(chosen) and selected[-1] > 0,
        "can_down": bool(chosen) and selected[-1] < len(editor.siblings(blocks, selected)) - 1,
        "destinations": destinations,
        "chosen": chosen,
        "selected_kind": label,
        "shared_selected": is_shared,
        "can_share": can_share,
        "patterns": Pattern.objects.all(),
        "shared_blocks": SharedBlock.objects.all(),
        "last": len(blocks) - 1,
        "form": form,
        "photo_form": PhotoForm(auto_id="foto-%s"),  # ENC-161: s'envia a `website_page_photo_add`
        "images_on": business_settings.get(renderer.IMAGES),  # apagades, el diàleg ho avisa
        "groups": [
            (label, [(k, KINDS[k], icon(k), SYNONYMS[k]) for k in kinds])
            for label, kinds in groups()
        ],
        "history": editor.can(request, page, revision),
        "base": sent.get("base") or (editor.fingerprint(target) if target else ""),
        "screen": sent.get("screen") or secrets.token_urlsafe(8),  # vegeu `SAVED`
        "others": editor.touch(page, request.user),
        "autosave_ms": 1000 * business_settings.get("website.autosave_seconds"),
        "theme": "fosc" if request.GET.get("tema") == "fosc" else "clar",
        "versions": page.versions.order_by("-number")[:10],
        "share_warnings": pages.share_warnings(page),
        "review": review.located(page, blocks),
        "revision": revision,
        **pages.look_context(page),  # ENC-177: `look` i `look_options`
        # T-M07-26: el formulari de publicar, només a WP1b (el servei ho torna a comprovar).
        "can_publish": can_publish,
        "review_flow": pages.review_flow(),
        "in_review": pages.in_review(page),
    }
    if chosen:
        context["selected_name"] = summary(chosen, names.get(chosen.get("shared"), ""))
    if partial and previous is not None:
        context["preview"] = preview_parts(page, previous, blocks)
    template = "_editor_trossos.html" if partial else "page_editor.html"
    return render(request, f"website/admin/{template}", context, status=status)


def _done(request, page, previous: list, selected=None, status=200):
    """El final d'una acció: els trossos i els blocs que han canviat o, sense `editor-web.js`,
    la pàgina de nou. `status`: 409 si no s'ha fet (editor-web.js no en fa cap més al darrere)."""
    if request.headers.get("X-Editor"):
        return _editor(request, page, selected=selected, previous=previous, status=status)
    url = reverse("administration:website_page_editor", args=[page.pk])
    return redirect(f"{url}?bloc={editor.place_name(selected)}" if selected else url)


@never_cache
@require_http_methods(["GET"])
def editor_view(request, pk):
    page = get_object_or_404(Page, pk=pk)
    pages.require(request.user, page)  # «no trobat» també fora de l'abast (CA-M07-29)
    seen = request.headers.get("X-Editor-Revision", "")
    if seen.isdigit() and int(seen) != pages.draft_state(page)[1]:
        # ENC-158: la pantalla que tria és d'abans que algú altre desés, i el número que demana ja
        # pot ser d'un altre bloc. L'esborrany tal com és, sencer, i cap bloc triat.
        messages.error(request, _("L'esborrany ha canviat mentrestant: ara el veus tal com és. "
                                  "Torna a triar el bloc."))  # fmt: skip
        return _editor(request, page, selected=(-1,), status=409, previous=[])
    return _editor(request, page)


def revision_of(request) -> int:
    """La revisió de l'esborrany que té la pantalla; sense, una que no coincideix mai."""
    value = request.POST.get("revision", "")
    return int(value) if value.isdigit() else -1


def save_block(request, page, blocks: list, place: tuple) -> tuple[BlockForm, int, int | None]:
    """Desa el formulari del bloc de `place`. Estat 200: desat; 400: no és vàlid; 409: algú altre ha
    canviat o mogut aquest bloc des que es va obrir (CA-M07-32: no se li esborra res). La revisió
    nova només torna si la pantalla estava al dia (si no, l'ha de tornar a carregar)."""
    old = editor.block_at(blocks, place)
    form = BlockForm(old["kind"], request.POST, block=old)
    if not form.is_valid():
        return form, 400, None
    base, screen = request.POST.get("base", ""), request.POST.get("screen", "")
    # La miniatura d'un vídeo es baixa abans de bloquejar la pàgina (cap espera a la xarxa amb el
    # bloqueig posat).
    prepared = video.with_thumbnail(form.to_block(old), request.user, old)
    extra = {"thumbnail": prepared["thumbnail"]} if prepared.get("thumbnail") else {}

    resent = False

    def compute(current):
        nonlocal resent
        try:
            there = editor.block_at(current, place)
        except (ValueError, IndexError):
            raise pages.DraftConflict from None
        now = editor.fingerprint(there)
        # La resposta de l'últim desat es va perdre i el navegador el torna a enviar: el bloc
        # encara és el que va desar amb aquesta `base`, i l'envia la mateixa pintada del panell
        # (una altra pestanya de la mateixa sessió, o el formulari d'un bloc igual, no ho són). Si
        # algú altre l'ha canviat després, és un conflicte com qualsevol altre.
        last = request.session.get(SAVED, [])
        mine = bool(screen) and last[4:] == [screen]
        resent = base != now and mine and last[:3] == [page.pk, base, now]
        if base != now and not resent:
            raise pages.DraftConflict
        block = {**form.to_block(there), **extra}
        return editor.apply(current, "update", place, block=block)

    try:
        draft, before = editor.change(request, page, compute, revision=None)
    except ValidationError as error:  # també `DraftConflict`
        form.add_error(None, error)
        return form, 409 if isinstance(error, pages.DraftConflict) else 400, None
    # Al dia: la pantalla tenia la revisió d'abans o, si reenvia, ja hi anava amb el primer
    # enviament i ningú no ha desat des de llavors.
    seen = request.session[SAVED][3] if resent else revision_of(request)
    revision = draft.revision if before == seen else None
    saved = editor.fingerprint(editor.block_at(draft.blocks, place))
    request.session[SAVED] = [page.pk, base, saved, revision, screen]
    return form, 200, revision


def _target(action: str, place: tuple, to: tuple = ()) -> tuple | None:
    """Quin bloc queda triat després de l'acció."""
    if action == "move":
        return editor.landing(place, to)
    if action == "look":  # l'aspecte: el bloc que hi hagués triat, si n'hi ha
        return place if place[-1] >= 0 else None
    if action in ("hide", "update", "photo", "frame", "columns"):
        return place
    step = {**dict.fromkeys(("add", "down", "duplicate", "paste"), 1), "up": -1}.get(action)
    return (*place[:-1], place[-1] + step) if step else None


@never_cache
@require_POST
def editor_action_view(request, pk):
    page = get_object_or_404(Page, pk=pk)
    pages.require(request.user, page)
    action = request.POST.get("action", "")
    # El que té la pantalla, si la seva revisió és la bona (si no, l'acció dona 409).
    previous = editor.editing_blocks(page)
    try:
        # Sense historial o sense desar res, també: la pantalla és d'abans que algú altre desés.
        behind = revision_of(request) != pages.draft_state(page)[1]
        if action in ("undo", "redo", "copy") and behind:
            raise pages.DraftConflict
        if action in ("undo", "redo"):
            if not editor.step(request, page, action, revision=revision_of(request)):
                messages.error(request, _("No hi ha res per desfer o refer."))
            return _done(request, page, previous)
        index = editor.parse_place(request.POST.get("index", "-1"))
        order = [int(i) for i in request.POST.get("order", "").split(",") if i != ""]
        if action == "copy":  # no desa res: el bloc queda a la sessió, per a qualsevol pàgina
            request.session[CLIPBOARD] = editor.block_at(previous, index)
            copied = _("Bloc copiat. El pots enganxar aquí o en una altra pàgina.")
            messages.success(request, copied)
            return _done(request, page, previous, index)
        if action == "update":
            form, status, revision = save_block(request, page, previous, index)
            if status == 400:
                # Porta la revisió actual: si algú altre havia desat, també la vista prèvia sencera.
                return _editor(request, page, form=form, selected=index, status=status,
                               previous=[] if behind else None)  # fmt: skip
            if status == 409:  # el formulari, de nou amb el bloc tal com és ara
                messages.error(request, " ".join(form.non_field_errors()))
                return _done(request, page, [], index, status=409)
            if revision is None:  # algú altre havia desat abans: la vista prèvia, sencera
                previous = []
            target, moved = index, ""
        elif action == "look":  # ENC-177: tota la pàgina; el que no s'envia no canvia
            look = {name: request.POST[name] for name in pages.LOOK if name in request.POST}
            editor.change(request, page, lambda blocks: blocks, look=look,
                          revision=revision_of(request))  # fmt: skip
            target, moved = _target(action, index), ""
        else:
            names = ("ref", "field", "position", "crop", "focal")
            photo = {name: request.POST.get(name, "") for name in names}
            to = editor.parse_place(request.POST.get("to", "")) if action == "move" else ()
            columns = int(request.POST.get("columns") or 0)
            target = _target(action, index, to)
            if action == "move" and target == index and not behind:  # ja és on el deixen anar
                messages.success(request, editor.where(previous, index))
                return _done(request, page, previous, index)

            def compute(current):
                return editor.apply(current, action, index, kind=request.POST.get("kind", ""),
                                    order=order, block=request.session.get(CLIPBOARD),
                                    photo=photo, to=to, columns=columns)  # fmt: skip

            if action == "frame" and not behind:  # el retall, abans de bloquejar la pàgina
                media.ensure_crops([editor.block_at(compute(previous), index)])
            draft, _before = editor.change(request, page, compute, revision=revision_of(request))
            # El que canvia de lloc diu on ha quedat (ENC-162, criteri 3).
            moved = "" if target in (None, index) else f" {editor.where(draft.blocks, target)}"
    except (ValueError, IndexError):
        # 409, com tot el que no s'ha fet: `editor-web.js` no envia el formulari que esperava i,
        # si era «Desa el bloc», deixa el text a la pantalla.
        gone = _("Aquest bloc ja no hi és: no s'ha desat res.")
        refused = _("Aquesta acció no es pot fer amb aquest bloc.")
        messages.error(request, gone if action == "update" else refused)
        return _done(request, page, [], status=409)
    except ValidationError as error:  # sobretot `DraftConflict`: ara amb l'esborrany actual
        messages.error(request, " ".join(error.messages))
        status = 409 if isinstance(error, pages.DraftConflict) else 400
        return _editor(request, page, status=status, previous=[])
    messages.success(request, _("Esborrany desat.") + moved)
    return _done(request, page, previous, target)
