"""Càrrega inicial de l'inventari (T-M03-17; P-M03-G; MT13). Sense MT13, «no trobat», abans de
llegir cap fitxer; el servei (`imports`) ho torna a comprovar. El fitxer es llegeix en memòria,
fins a la mida màxima de la importació de la 00, i no es desa (RN-101): la vista exterior és
exempta de CSRF només per canviar el gestor de pujada abans que el CSRF llegeixi el POST, com a
l'extracte bancari; `_upload` sí que està protegida."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.core.permissions import has_perm, permission_required
from apps.core.views.bank_statement import _InMemory

from . import imports
from .access import LOAD, TYPES
from .models import EquipmentType
from .views import _csv

HISTORY = 20


def _page(request, *, preview=None, error=None, undo_error=None, status=200):
    context = {
        "preview": preview,
        "error": error,
        "undo_error": undo_error,
        "batches": imports.batches()[:HISTORY],
        "columns": imports.COLUMNS,
        "types": EquipmentType.objects.filter(active=True),
        "can_types": has_perm(request.user, TYPES),
    }
    return render(request, "equipment/load.html", context, status=status)


@csrf_exempt
@never_cache
@permission_required(LOAD, write=True)
@require_http_methods(["GET", "POST"])
def load_view(request):
    handler = _InMemory(request)
    request.upload_handlers = [handler]  # abans que res llegeixi el POST
    return _upload(request, handler)


@csrf_protect
def _upload(request, handler):
    if request.method == "GET":
        return _page(request)
    files = request.FILES.getlist("fitxer")
    if handler.too_large:
        return _page(request, error=_("El fitxer supera la mida màxima d'1 MB."), status=413)
    if len(files) != 1:
        return _page(request, error=_("Tria un sol fitxer."), status=400)
    try:
        preview = imports.preview(files[0].read(), by=request.user, request=request)
    except ValidationError as error:
        return _page(request, error=error.messages[0], status=400)
    return _page(request, preview=preview)


@never_cache
@permission_required(LOAD, write=True)
@require_POST
def confirm_view(request):
    try:
        count = imports.confirm(
            request.POST.get("testimoni", ""),
            by=request.user,
            exclude_errors=request.POST.get("exclou_errors") == "1",
            request=request,
        )
    except ValidationError as error:
        return _page(request, error=error.messages[0], status=400)
    messages.success(
        request,
        ngettext(
            "S'ha afegit %(count)s peça a l'inventari.",
            "S'han afegit %(count)s peces a l'inventari.",
            count,
        )
        % {"count": count},
    )
    return redirect("administration:equipment_load")


@never_cache
@permission_required(LOAD, write=True)
@require_POST
def undo_view(request, batch_id):
    batch = get_object_or_404(imports.batches(), pk=batch_id)
    reason = request.POST.get("motiu", "")
    try:
        count = imports.undo(batch, by=request.user, reason=reason, request=request)
    except ValidationError as error:
        return _page(request, undo_error=error.messages[0], status=400)
    messages.success(
        request,
        ngettext(
            "Càrrega desfeta: s'ha esborrat %(count)s peça de l'inventari.",
            "Càrrega desfeta: s'han esborrat %(count)s peces de l'inventari.",
            count,
        )
        % {"count": count},
    )
    return redirect("administration:equipment_load")


@never_cache
@permission_required(LOAD, write=True)
@require_GET
def template_view(request):
    return _csv("inventari.csv", imports.COLUMNS, [])
