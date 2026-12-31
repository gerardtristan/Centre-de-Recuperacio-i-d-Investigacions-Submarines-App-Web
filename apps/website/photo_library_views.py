"""La biblioteca de fotos a l'administració (ENC-178; RN-M07-29): el llistat amb carpetes, etiquetes
i cercador (el text va per POST i no queda a l'adreça ni als registres), la fitxa de cada foto, i
pujar, canviar i retirar. Els permisos i les regles, als serveis (`photo_library` i `media`)."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.core.listing import Listing, ListingForm
from apps.core.permissions import permission_required

from . import media
from . import photo_library as library
from .editor_forms import PhotoForm
from .models import MediaFolder, MediaTag
from .photo_uses import uses

LIST = "administration:website_library"
NO_FOLDER = "cap"
MOVED = "website.library.moved"  # a la sessió: l'últim moviment, per desfer-lo
TAGS_MAX = 10  # límits tècnics: etiquetes d'una foto i llargada de cada una
TAG_LENGTH = MediaTag._meta.get_field("name").max_length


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


class LibraryPhotoForm(PhotoForm):
    """El que demana una pàgina en pujar una foto, però sense exigir-ho tot: qui té WP3 la pot
    completar després (P-M07-C). Fins llavors no es pot publicar enlloc."""

    folder = forms.ModelChoiceField(
        MediaFolder.objects.all(), label=gettext_lazy("Carpeta"), required=False,
        empty_label=gettext_lazy("Sense carpeta"),
    )  # fmt: skip
    tags = forms.CharField(
        label=gettext_lazy("Etiquetes"), max_length=500, required=False,
        help_text=gettext_lazy("Separades per comes. No hi posis noms de persones."),
    )  # fmt: skip

    def __init__(self, *args, asset=None, **kwargs):
        if asset:
            fields = ("alt_text", "author", "licence_note", "people_consent", "folder")
            kwargs["initial"] = {name: getattr(asset, name) for name in fields} | {
                "shows_people": "si" if asset.shows_people else "no",
                "shows_minors": {True: "si", False: "no", None: ""}[asset.shows_minors],
                "tags": ", ".join(tag.name for tag in asset.tags.all()),
            }
        super().__init__(*args, **kwargs)
        self.fields["licence_note"].required = False
        if asset:
            del self.fields["photo"]

    def clean_tags(self):
        names = [" ".join(name.split()) for name in self.cleaned_data["tags"].split(",")]
        names = list({name.casefold(): name for name in names if name}.values())
        if len(names) > TAGS_MAX or any(len(name) > TAG_LENGTH for name in names):
            raise ValidationError(
                _("Com a màxim, %(count)s etiquetes de %(length)s caràcters cada una.")
                % {"count": TAGS_MAX, "length": TAG_LENGTH}
            )
        return names

    def clean(self):
        data = forms.Form.clean(self)  # sense les exigències de `PhotoForm`
        if data.get("shows_people") is False:
            data.update(people_consent=False, shows_minors=False)
        data["author"] = data.get("author") or media.unknown_author()
        return data


class OwnPhotoForm(PhotoForm):
    """El que corregeix qui la va pujar des d'una pàgina, sense WP3 (P-1378 B, decisió 142)."""

    def __init__(self, *args, asset, **kwargs):
        kwargs["initial"] = {name: getattr(asset, name) for name in media.OWN_FIELDS}
        super().__init__(*args, **kwargs)
        self.fields = {name: self.fields[name] for name in media.OWN_FIELDS}

    def clean_author(self):
        return self.cleaned_data["author"] or media.unknown_author()


class RetireForm(forms.Form):
    reason = forms.CharField(label=gettext_lazy("Motiu de la retirada"), max_length=300)
    confirmed = forms.BooleanField(
        label=gettext_lazy("Sé on surt i la vull retirar igualment"), required=False
    )


class FolderForm(forms.Form):
    name = forms.CharField(
        label=gettext_lazy("Nom de la carpeta"),
        max_length=MediaFolder._meta.get_field("name").max_length,
        help_text=gettext_lazy("No hi posis noms de persones."),
    )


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
    places = uses([str(photo.key) for photo in listing.page], request.user)
    for photo in listing.page:
        photo.people, photo.uses = library.people_text(photo), places[str(photo.key)]
    counts = dict(photos.order_by().values_list("folder").annotate(n=Count("pk")))
    context = {
        "folders": [(value, label, sum(counts.values()) if value == "" else
                     counts.get(None if value == NO_FOLDER else int(value), 0))
                    for value, label in form.fields["carpeta"].choices],
        "folder": data.get("carpeta", ""),
        "can_manage": library.can_manage(request.user),
        "moved": MOVED in request.session,
    }  # fmt: skip
    return listing.render("website/admin/library.html", context)


@never_cache
@require_http_methods(["GET", "POST"])
@permission_required(media.PERMISSION, write=True)
def add_view(request):
    form = LibraryPhotoForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        details = dict(form.cleaned_data)
        try:
            asset = library.add(details.pop("photo"), actor=request.user, **details)
        except ValidationError as error:
            form.add_error("photo", error.messages)
        else:
            messages.success(request, _("Foto desada a la biblioteca."))
            return redirect("administration:website_library_photo", asset.key)
    return render(request, "website/admin/library_add.html", {"form": form})


def _form_class(account, photo):
    if library.can_manage(account):
        return LibraryPhotoForm
    return OwnPhotoForm if library.can_correct(account, photo) else None


def _photo_page(request, photo, *, form=None, retire_form=None, status=200):
    manage, form_class = library.can_manage(request.user), _form_class(request.user, photo)
    context = {
        "photo": photo,
        "people": library.people_text(photo),
        "uses": uses([str(photo.key)], request.user)[str(photo.key)],
        "form": form or (form_class and form_class(asset=photo)),
        "retire_form": (retire_form or RetireForm(auto_id="retira-%s")) if manage else None,
    }
    return render(request, "website/admin/library_photo.html", context, status=status)


@never_cache
@require_http_methods(["GET", "POST"])
def photo_view(request, key):
    photo = get_object_or_404(library.visible(request.user), key=key)
    if request.method == "GET":
        return _photo_page(request, photo)
    form_class = _form_class(request.user, photo)
    if form_class is None:
        raise Http404
    form = form_class(request.POST, asset=photo)
    if not form.is_valid():
        return _photo_page(request, photo, form=form, status=400)
    before = photo.publishable
    save = library.correct if form_class is OwnPhotoForm else library.save
    photo = save(photo, actor=request.user, **form.cleaned_data)
    messages.success(request, _("Dades de la foto desades."))
    if before and not photo.publishable:
        messages.warning(request, _("Ara no es pot publicar: ja no es veu enlloc de la web."))
    return redirect("administration:website_library_photo", photo.key)


@never_cache
@require_POST
@permission_required(media.PERMISSION, write=True)
def retire_view(request, key):
    photo = get_object_or_404(library.visible(request.user), key=key)
    form = RetireForm(request.POST, auto_id="retira-%s")
    if form.is_valid():
        try:
            library.retire(photo, actor=request.user, **form.cleaned_data)
        except ValidationError as error:
            field = "confirmed" if error.code == "in_use" else None
            form.add_error(field, error.messages)
        else:
            messages.success(request, _("Foto retirada: ja no es veu enlloc de la web."))
            return redirect(LIST)
    return _photo_page(request, photo, retire_form=form, status=400)


@never_cache
@require_http_methods(["GET", "POST"])
@permission_required(media.PERMISSION, write=True)
def folder_view(request, pk=None):
    """Una carpeta nova o, amb `pk`, canviar-ne el nom o esborrar-la."""
    folder = get_object_or_404(MediaFolder, pk=pk) if pk else None
    if folder and request.POST.get("accio") == "esborra":
        library.delete_folder(folder, actor=request.user)
        messages.success(request, _("Carpeta esborrada. Les fotos continuen a la biblioteca."))
        return redirect(LIST)
    form = FolderForm(request.POST or None, initial={"name": folder.name if folder else ""})
    if request.method == "POST" and form.is_valid():
        try:
            library.save_folder(folder, form.cleaned_data["name"], actor=request.user)
        except ValidationError as error:
            form.add_error("name", error.messages)
        else:
            messages.success(request, _("Carpeta desada."))
            return redirect(LIST)
    return render(request, "website/admin/library_folder.html", {"form": form, "folder": folder})
