"""Importació de titulacions des de Cluber (T-M02-31; AC29 amb «Sí»). La recepció del fitxer és
la de la prova de Cluber del 01 (`members.views.admin`): un sol fitxer, en memòria, mai al disc.
La pantalla mostra el número de registre i el text de la titulació, mai el nom ni el document.
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http.multipartparser import MultiPartParserError
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.http import require_http_methods, require_POST

from apps.core.models import ImportBatch
from apps.core.permissions import permission_required
from apps.members.imports import cluber
from apps.members.views.admin import (
    BODY_CEILING,
    FIELD,
    RECEPTION_MESSAGES,
    _declared_length,
    _OneFileInMemory,
)

from .. import certification_import as importer
from ..permissions import CERTIFICATIONS
from . import see_other

KIND_LABELS = {"level": _("Nivell"), "speciality": _("Especialitat"), "": "—"}


@csrf_exempt
@never_cache
@require_http_methods(["GET", "POST"])
@permission_required(CERTIFICATIONS, write=True)
def certification_import_view(request):
    handler = _OneFileInMemory(request)
    request.upload_handlers = [handler]  # abans que res llegeixi el POST
    if request.method == "POST" and _declared_length(request) > BODY_CEILING:
        return _page(request, reception="too_large", status=413)
    try:
        return _protected(request, handler)
    except MultiPartParserError:
        return _page(request, reception="unreadable", status=400)


@csrf_protect
def _protected(request, handler):
    if request.method == "GET":
        return _page(request)
    files = request.FILES.getlist(FIELD)
    problem = handler.problem
    if problem is None and len(files) != 1:
        problem = "no_file" if not files else "too_many_files"
    if problem:
        return _page(request, reception=problem, status=413 if problem == "too_large" else 400)
    data = files[0].read()
    if request.POST.get("accio") == "importa":
        try:
            counts = importer.confirm(
                data, by=request.user, fingerprint=request.POST.get("empremta", ""),
                request=request,
            )  # fmt: skip
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            return _page(request, done=counts)
    result = importer.preview(data, by=request.user)
    importer.record_preview(result, by=request.user, request=request)
    return _page(request, result=result)


def _page(request, *, result=None, reception=None, done=None, status=200):
    context = {
        "reception": RECEPTION_MESSAGES.get(reception),
        "result": result,
        "done": done,
        "allowed": importer.is_allowed(),
        "batches": importer.batches(),
    }
    if result is not None and result.rejected:
        code = result.rejected
        context["rejection"] = importer.MESSAGES.get(code) or cluber.MESSAGES[code]
    elif result is not None:
        context["items"] = [
            (i.row, KIND_LABELS[i.kind], i.text, i.result, importer.MESSAGES.get(i.reason, ""))
            for i in result.items
        ]
    return render(request, "activities/certification_import.html", context, status=status)


@never_cache
@require_POST
@permission_required(CERTIFICATIONS, write=True)
def certification_import_undo_view(request, pk):
    """Desfà una importació (P-445, P-923), amb motiu; el servei torna a comprovar-ho tot."""
    batch = get_object_or_404(ImportBatch, pk=pk, kind=ImportBatch.Kind.CERTIFICATIONS)
    try:
        count = importer.undo(
            batch, by=request.user, reason=request.POST.get("motiu", ""), request=request
        )
    except ValidationError as error:
        messages.error(request, error.messages[0])
    else:
        messages.success(
            request,
            ngettext(
                "Importació desfeta: s'ha esborrat %(count)s titulació.",
                "Importació desfeta: s'han esborrat %(count)s titulacions.",
                count,
            )
            % {"count": count},
        )
    return see_other("administration:certification_import")
