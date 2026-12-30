"""Les fotos de les activitats a la biblioteca (ENC-178; RN-M07-29): cada activitat, una carpeta de
només lectura. Què en veu cada compte ho diu el 02 (`activities.photo_folders`)."""

from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.activities import photo_folders
from apps.core.listing import PER_PAGE

from . import photo_library as library
from .photo_uses import uses


@never_cache
@require_GET
def activities_view(request):
    library.require_open(request.user)
    found = Paginator(photo_folders.folders(request.user), PER_PAGE)
    page = found.get_page(request.GET.get("pagina"))
    return render(request, "website/admin/library_activities.html", {"page": page})


@never_cache
@require_GET
def activity_view(request, pk):
    library.require_open(request.user)
    activity = get_object_or_404(photo_folders.folders(request.user), pk=pk)
    photos = photo_folders.photos(request.user, activity)
    places = uses([photo.ref for photo in photos if photo.ref], request.user)
    context = {
        "activity": activity,
        "photos": [(p, library.people_text(p), places.get(p.ref, [])) for p in photos],
    }
    return render(request, "website/admin/library_activity.html", context)
