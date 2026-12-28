"""Obrir un document d'una llicència (ENC-134; RN-M06-29). La mateixa vista per al titular i per a
l'administració: l'entrada i el doble factor els posa la ruta, i qui el pot obrir, el servei."""

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_GET

from . import documents


@require_GET
def document_view(request, attachment_id):
    attachment = get_object_or_404(documents.live(), pk=attachment_id)
    content, file = documents.open_document(request.user, attachment, request=request)
    response = HttpResponse(content, content_type=file.content_type)
    # Les mateixes capçaleres que `core.views.private_file`.
    response["Content-Disposition"] = content_disposition_header(
        not file.content_type.startswith("image/"), file.download_name
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "no-store"
    response["Referrer-Policy"] = "no-referrer"
    return response
