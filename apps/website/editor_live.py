"""Vista prèvia en viu, desat automàtic, avís d'edició simultània, compartir, publicar i tornar a
una versió (T-M07-06b, decisió 106; RN-M07-13, 14, 16 i 23; HU-M07-02; CA-M07-20 i 32). Tot demana
WP1a; publicar i tornar a una versió, també WP1b (el servei, T-M07-26), i enviar a revisió és
RN-M07-24. La vista prèvia només s'obre amb sessió, dins de l'editor (mateix origen), mai per una
adreça pública."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_GET, require_POST

from . import csp, editor, page_templates, pages
from . import render as renderer
from .editor_forms import summary
from .editor_views import DetailsForm, preview_parts, revision_of, save_block
from .editor_views import _editor as render_editor
from .models import Page, PageVersion

EDITOR = "administration:website_page_editor"


def _page(request, pk) -> Page:
    page = get_object_or_404(Page, pk=pk)
    pages.require(request.user, page)  # «no trobat» també fora de l'abast (CA-M07-29)
    return page


@never_cache
@xframe_options_sameorigin
@csp.public  # la de la web que pinta: tampoc aquí cap guió ni estil en línia (ENC-159)
@require_GET
def preview_view(request, pk):
    """RN-M07-23: l'esborrany amb els blocs reals; cada bloc porta el seu número per triar-lo."""
    page = _page(request, pk)
    return _preview(request, page, editor.editing_blocks(page))


@never_cache
@xframe_options_sameorigin
@csp.public
@require_GET
def template_preview_view(request, template):
    """ENC-177 (3): l'exemple d'una plantilla, pintat com la pàgina que se'n crearà, per a la
    miniatura de «Pàgina nova». No desa res; demana el mateix que crear una pàgina."""
    pages.require(request.user)
    if template not in Page.Template.values:
        raise Http404
    page = Page(template=template, title=Page.Template(template).label)
    return _preview(request, page, page_templates.example(template))


def _preview(request, page, blocks):
    content = renderer.render_blocks(blocks, page, preview=True)
    theme = "dark" if request.GET.get("tema") == "fosc" else "light"
    context = {"page": page, "content": content, "theme": theme, **pages.look_context(page)}
    # No torna a desar la sessió: si acaba després d'una acció, hi tornaria l'historial d'abans.
    request.session.modified = False
    return render(request, "website/admin/page_preview.html", context)


@never_cache
@require_POST
def autosave_view(request, pk):
    """Desat automàtic del bloc triat (si porta `index`) i, sempre, qui més té la pàgina oberta."""
    page = _page(request, pk)
    others = editor.touch(page, request.user)
    if "index" not in request.POST:
        return JsonResponse({"others": others})
    blocks = editor.editing_blocks(page)
    try:
        place = editor.parse_place(request.POST["index"])
        form, status, revision = save_block(request, page, blocks, place)
    except (ValueError, IndexError):
        gone = _("Aquest bloc ja no hi és. Copia el text si el vols conservar i clica «Desa el "
                 "bloc» per continuar.")  # fmt: skip
        return JsonResponse({"error": gone, "others": others}, status=409)
    if status != 200:
        errors = [str(e) for errors in form.errors.values() for e in errors]
        if status == 409:  # com se'n surt sense perdre el que s'ha escrit
            errors.append(_("Si vols conservar el teu text, copia'l abans: «Desa el bloc» torna a "
                            "carregar la versió actual."))  # fmt: skip
        return JsonResponse({"error": " ".join(errors), "others": others}, status=status)
    # `revision` és None si algú altre havia desat abans: la pantalla ha de tornar a carregar
    # abans de fer cap altra acció sobre la llista, i rep la vista prèvia sencera. Si no, de la
    # vista prèvia només torna el bloc desat (ENC-158).
    saved = editor.editing_blocks(page)
    parts = preview_parts(page, blocks if revision is not None else [], saved)
    context = {"tros": "previa", "preview": parts}
    block = editor.block_at(saved, place)
    return JsonResponse({
        "base": editor.fingerprint(block), "revision": revision, "others": others,
        "name": summary(block),
        "previa": render_to_string("website/admin/_editor_trossos.html", context),
    })  # fmt: skip


@never_cache
@require_POST
def details_view(request, pk):
    """ENC-030 (b): el títol i l'adreça d'una pàgina ja creada (RN-M07-18, CA-M07-19)."""
    page = _page(request, pk)
    if page.status == Page.Status.PUBLISHED:
        pages.require_publish(request.user, page)
    form = DetailsForm(request.POST, instance=page, prefix="pagina")
    if not form.is_valid():
        return render_editor(request, _page(request, pk), details=form, status=400)
    page, _warnings = pages.save_page(_page(request, pk), actor=request.user, **form.cleaned_data)
    messages.success(request, _("Títol i adreça desats."))
    return redirect(EDITOR, page.pk)


@never_cache
@require_POST
def share_view(request, pk):
    """RN-M07-13: el títol i la descripció per compartir; massa llargs, un avís."""
    page = _page(request, pk)
    fields = {k: request.POST.get(k, "").strip() for k in ("share_title", "share_description")}
    try:
        page, warnings = pages.save_page(page, actor=request.user, **fields)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
        return redirect(EDITOR, page.pk)
    messages.success(request, _("Dades per compartir desades."))
    for warning in warnings:
        messages.warning(request, warning)
    return redirect(EDITOR, page.pk)


@never_cache
@require_POST
def publish_view(request, pk):
    """Publica el que s'edita (RN-M07-03; queda al registre, RN-M07-14 i CA-M07-20)."""
    page = _page(request, pk)
    try:
        version = pages.publish_draft(page, request.user, request.POST.get("note", ""),
                                      revision=revision_of(request))  # fmt: skip
    except pages.DraftConflict as error:
        messages.error(request, " ".join(error.messages))
        return render_editor(request, page, status=409)  # amb l'esborrany tal com és ara
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Publicada la versió %(n)s.") % {"n": version.number})
    return redirect(EDITOR, page.pk)


@never_cache
@require_POST
def request_review_view(request, pk):
    """RN-M07-24 (T-M07-26): WP1a envia l'esborrany a revisió; WP1b el publica."""
    page = _page(request, pk)
    try:
        pages.request_review(page, request.user, revision=revision_of(request))
    except pages.DraftConflict as error:
        messages.error(request, " ".join(error.messages))
        return render_editor(request, page, status=409)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Esborrany enviat a revisió."))
    return redirect(EDITOR, page.pk)


@never_cache
@require_POST
def revert_view(request, pk, number):
    """HU-M07-02: torna a publicar una versió anterior. L'esborrany que hi hagués es pot recuperar
    amb «Desfés»."""
    page = _page(request, pk)
    version = get_object_or_404(PageVersion, page=page, number=number)
    try:
        with transaction.atomic():  # sobre una revisió antiga, ni es publica ni es desa res
            new = pages.revert_to(version, request.user)
            editor.change(request, page, lambda _blocks: new.blocks, look=version.look,
                          revision=revision_of(request))  # fmt: skip
    except pages.DraftConflict as error:
        messages.error(request, " ".join(error.messages))
        return render_editor(request, page, status=409)  # amb l'esborrany tal com és ara
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Publicada la versió %(n)s.") % {"n": new.number})
    return redirect(EDITOR, page.pk)
