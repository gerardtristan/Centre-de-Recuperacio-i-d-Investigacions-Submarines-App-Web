"""Fotos de l'editor amb sessió (T-M07-30, T-DX-180; RN-M07-22 i 23): la miniatura de cada foto
del selector i les fotos de l'esborrany a la vista prèvia, encara que no surtin publicades. Només
a l'administració i amb WP1a (`website.pages`) o WP3 (`website.media`); qui en pot triar des de la
biblioteca (WP2 o AC7, ENC-178), només les publicables; sense, «no trobat».
- De la biblioteca: una imatge activa; `?w=480` dona la mida en WebP si n'hi ha (la miniatura del
  selector, T-DX-180), com la vista pública.
- D'una activitat (`activitat-<n>`): només si el 02 encara la dona com a publicable.

ENC-161 (RN-M07-28): `page_photo_add_view` puja una foto des d'una pàgina, amb WP1a sobre aquella
pàgina. Posar-la a la pàgina, retallar-la i triar-ne el punt central són accions de l'editor
(`website_page_editor_action`: `add`, `photo` i `frame`)."""

import uuid

from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from apps.activities import public as activities
from apps.core.permissions import has_perm

from . import blocks as catalog
from . import media, pages, photo_library
from .editor_forms import PhotoForm
from .models import MediaAsset, Page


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
    every = has_perm(user, pages.PERMISSION) or has_perm(user, media.PERMISSION)
    if not (every or photo_library.can_pick(user)):
        raise Http404
    pk = catalog.activity_photo(ref)
    if pk is None:
        if not every and not media.usable(ref):  # ENC-178: qui només en tria, les publicables
            raise Http404
        response = _library(ref, request.GET.get("w", ""))
    else:
        found = activities.publishable_photo_content(pk)
        if found is None:
            raise Http404
        response = HttpResponse(found[1], content_type=found[0].content_type)
    response["X-Content-Type-Options"] = "nosniff"
    return response


@never_cache
@require_POST
def page_photo_add_view(request, pk):
    """201 amb la foto desada a la biblioteca, o 400 amb els errors de cada camp de `PhotoForm`."""
    page = get_object_or_404(Page, pk=pk)
    pages.require(request.user, page)
    form = PhotoForm(request.POST, request.FILES)
    if form.is_valid():
        details = {k: v for k, v in form.cleaned_data.items() if k != "photo"}
        try:
            photo = form.cleaned_data["photo"]
            asset = pages.upload_photo(page, photo, request.user, **details)
        except ValidationError as error:
            form.add_error("photo", error.messages)
        else:
            ref = str(asset.key)
            return JsonResponse({
                "ref": ref, "url": reverse("administration:website_photo", args=[ref]),
                "alt_text": asset.alt_text, "credit": media.credit(asset.author),
            }, status=201)  # fmt: skip
    return JsonResponse({"errors": form.errors}, status=400)
