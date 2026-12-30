"""La biblioteca de fotos a l'administració (ENC-178; RN-M07-29): el llistat amb carpetes, etiquetes
i cercador (el text va per POST i no queda a l'adreça ni als registres). Els permisos i les regles,
als serveis (`photo_library` i `media`)."""

from django import forms
from django.db.models import Count
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.listing import Listing, ListingForm

from . import photo_library as library
from .models import MediaFolder, MediaTag

LIST = "administration:website_library"
NO_FOLDER = "cap"


def folder_choices():
    return [(NO_FOLDER, _("Sense carpeta")),
            *((str(f.pk), f.name) for f in MediaFolder.objects.all())]  # fmt: skip


class LibraryFilter(ListingForm):
    carpeta = forms.ChoiceField(label=gettext_lazy("Carpeta"), required=False)
    etiqueta = forms.ChoiceField(label=gettext_lazy("Etiqueta"), required=False)

    def __init__(self, request, photos):
        super().__init__(request, search_label=_("Cerca una foto"))
        self.fields["carpeta"].choices = [("", _("Totes")), *folder_choices()]
        tags = MediaTag.objects.filter(photos__in=photos).distinct()
        self.fields["etiqueta"].choices = [("", _("Totes")), *((str(t.pk), t.name) for t in tags)]


@never_cache
@require_http_methods(["GET", "POST"])
def library_view(request):
    photos = library.visible(request.user)
    form = LibraryFilter(request, photos)
    data, found = form.filters, photos
    if data.get("carpeta"):
        chosen = data["carpeta"]
        found = found.filter(folder=None if chosen == NO_FOLDER else chosen)
    if data.get("etiqueta"):
        found = found.filter(tags=data["etiqueta"])
    if data.get("q"):
        found = library.search(found, data["q"])
    listing = Listing(
        request, form, found.select_related("folder").prefetch_related("tags"),
        orders={"data": ["uploaded_at"], "nom": ["alt_text"]}, default="-data",
    )  # fmt: skip
    for photo in listing.page:
        photo.people = library.people_text(photo)
    counts = dict(photos.order_by().values_list("folder").annotate(n=Count("pk")))
    context = {
        "folders": [(value, label, sum(counts.values()) if value == "" else
                     counts.get(None if value == NO_FOLDER else int(value), 0))
                    for value, label in form.fields["carpeta"].choices],
        "folder": data.get("carpeta", ""),
        "can_manage": library.can_manage(request.user),
    }  # fmt: skip
    return listing.render("website/admin/library.html", context)
