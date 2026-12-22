"""Notícies (T-M07-08; P-M07-B, RN-M07-02, 05, 10 i 14).

- Públiques declarades (RN-M07-01): la llista i el detall de les publicades; un esborrany, una
  retirada o una que no existeix donen el mateix «no trobat». La foto, per la vista pública
  `media_view` (P-489), que la torna a comprovar a cada petició, darrere de
  `website.public_images_enabled` (apagat, D2).
- Les pantalles d'administració (WP2) esperen el torn del nucli (vegeu `docs/estat/M07.md`).
"""

import os
import re

from django.contrib.auth.decorators import login_not_required
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.shortcuts import render
from django.utils.http import content_disposition_header
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_safe

from apps.activities import public as activities
from apps.core import business_settings

from . import media, news
from .views import switched_on

# D2 (pla d'acceleració F2-6): apagat, cap foto pública; les notícies es veuen sense.
IMAGES = "website.public_images_enabled"
# P-774: un sol rang, `bytes=inici-fi`, `bytes=inici-` o `bytes=-sufix` (RFC 9110 §14.1.2).
# Fins a 15 xifres: més no cap en cap fitxer, i `int()` aixeca ValueError passades les 4.300.
BYTE_RANGE = re.compile(r"bytes=(\d{0,15})-(\d{0,15})", re.IGNORECASE)
CHUNK = 64 * 1024  # mida de lectura del tros, no un valor de negoci


@login_not_required
@require_GET
def public_list_view(request):
    size = business_settings.get(news.PAGE_SIZE)
    page = Paginator(news.published(), size).get_page(request.GET.get("pagina"))
    return render(request, "website/news_list.html", {"page": page})


@login_not_required
@require_GET
def public_detail_view(request, slug):
    context = {"item": news.get_published(slug), "images_on": business_settings.get(IMAGES)}
    return render(request, "website/news_detail.html", context)


@login_not_required
@never_cache
def media_view(request, key):
    """La foto d'una pàgina o d'una notícia publicades (CA-M07-05; P-489), amb les fotos enceses, o
    un PDF, amb els PDF encesos (P-691). Abans de mirar el mètode, com `switched_on`."""
    asset = media.public_asset(str(key))
    if not business_settings.get(media.PDF_SWITCH if asset.content_type == media.PDF else IMAGES):
        raise Http404
    return _media(request, asset)


@require_safe
def _media(request, asset):
    """`?w=480` dona la mida en WebP si n'hi ha. Un PDF, sempre com a descàrrega (RN-M07-19).
    L'original (el vídeo propi) també per trossos, per a Safari de l'iPhone (P-774)."""
    width = request.GET.get("w", "")
    if asset.content_type == media.PDF:
        response = FileResponse(
            media.open_content(asset), content_type=media.PDF, as_attachment=True,
            filename="document.pdf",
        )  # fmt: skip
    elif width in asset.renditions:
        response = FileResponse(media.open_content(asset, width), content_type="image/webp")
    else:
        response = _original(request, asset)
        response["Accept-Ranges"] = "bytes"
    response["X-Content-Type-Options"] = "nosniff"
    return response


def _original(request, asset):
    """L'original, sempre amb el lector per trossos, també sencer (P-834: a Scaleway no es baixa
    l'objecte sencer). P-774: un rang dona 206 només amb el tros i, fora del fitxer, 416. Sense
    rang, mal format, amb diversos rangs o amb `If-Range` (no tenim validadors): sencer amb 200,
    com permet la RFC 9110 §14.2."""
    size = media.content_size(asset)
    start, end, status = 0, size - 1, 200
    match = BYTE_RANGE.fullmatch(request.headers.get("Range", ""))
    if match and any(match.groups()) and "If-Range" not in request.headers:
        first, last = match.groups()
        if not first:  # sufix: els últims bytes
            start, end, status = max(size - int(last), 0), size - 1, 206
        elif not last or int(last) >= int(first):
            start, end, status = int(first), min(int(last or size - 1), size - 1), 206
        if status == 206 and start >= size:
            response = HttpResponse(status=416)
            response["Content-Range"] = f"bytes */{size}"
            return response
    length = end - start + 1
    response = StreamingHttpResponse(
        _piece(asset, start, length), status=status, content_type=asset.content_type
    )
    if status == 206:
        response["Content-Range"] = f"bytes {start}-{end}/{size}"
    response["Content-Length"] = length
    # El mateix que posava `FileResponse` (en línia, amb el nom del fitxer).
    disposition = content_disposition_header(False, os.path.basename(asset.storage_key))
    response["Content-Disposition"] = disposition
    return response


def _piece(asset, start, length):
    """Llegeix el tros a poc a poc; s'obre en començar a enviar (un HEAD no l'obre)."""
    if length <= 0:  # fitxer buit: res a llegir
        return
    reader = media.open_range(asset, start, length)
    try:
        while length > 0:
            chunk = reader.read(min(CHUNK, length))
            if not chunk:
                break
            length -= len(chunk)
            yield chunk
    finally:
        reader.close()


@login_not_required
@never_cache
@switched_on(IMAGES)
@require_GET
def activity_photo_view(request, pk):
    """Una foto d'activitat triada en un bloc (`activitat-<n>`) o d'«Activitats fetes» (T-M07-30;
    RN-M07-22): el 02 la torna a comprovar a cada petició; si ja no és publicable, «no trobat»."""
    found = activities.publishable_photo_content(pk)
    if found is None:
        raise Http404
    photo, content = found
    response = HttpResponse(content, content_type=photo.content_type)
    response["X-Content-Type-Options"] = "nosniff"
    return response
