"""Fotos de l'editor amb sessió (T-M07-30, T-DX-180; RN-M07-22 i 23): la miniatura de cada foto
del selector i les fotos de l'esborrany a la vista prèvia, encara que no surtin publicades. Només
a l'administració i amb WP1a (`website.pages`) o WP3 (`website.media`); sense, «no trobat».
- De la biblioteca: una imatge activa; `?w=480` dona la mida en WebP si n'hi ha (la miniatura del
  selector, T-DX-180), com la vista pública.
- D'una activitat (`activitat-<n>`): només si el 02 encara la dona com a publicable."""

import uuid

from django.http import FileResponse, Http404, HttpResponse, HttpResponseForbidden
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.activities import public as activities
from apps.core.permissions import has_perm
from apps.members import services as people

from . import blocks as catalog
from . import media, pages
from .models import MediaAsset


def _library(ref: str, width: str):
    try:
        key = uuid.UUID(ref)
    except ValueError:
        raise Http404 from None
    asset = MediaAsset.objects.filter(
        key=key, status=MediaAsset.Status.ACTIVE, content_type__startswith="image/"
    ).first()
    if asset is None:
        raise Http404
    if width in asset.renditions:
        return FileResponse(media.open_content(asset, width), content_type="image/webp")
    return FileResponse(media.open_content(asset), content_type=asset.content_type)


@never_cache
@require_GET
def photo_view(request, ref):
    user = request.user
    if not (has_perm(user, pages.PERMISSION) or has_perm(user, media.PERMISSION)):
        raise Http404
    pk = catalog.activity_photo(ref)
    if pk is None:
        response = _library(ref, request.GET.get("w", ""))
    else:
        found = activities.publishable_photo_content(pk)
        if found is None:
            raise Http404
        response = HttpResponse(found[1], content_type=found[0].content_type)
    response["X-Content-Type-Options"] = "nosniff"
    return response


@never_cache
@require_GET
def author_search_view(request):
    """T-M07-47 (P-880 B, decisió 112): el selector de l'autor d'una foto de la web, amb WP3.
    Sense permís, 403 (contracte del selector, sistema de disseny §6.32); sense sessió, la
    redirecció a l'entrada de sempre (`LoginRequiredMiddleware`). La cerca i els seus límits són
    del servei."""
    if not has_perm(request.user, media.PERMISSION, write=True):
        return HttpResponseForbidden()
    context = people.search_people(request.GET.get("q", ""))
    return render(request, "_selector_persones_resultats.html", context)
