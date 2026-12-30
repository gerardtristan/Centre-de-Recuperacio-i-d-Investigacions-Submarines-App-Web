"""Moure moltes fotos de la biblioteca alhora i desfer-ho (ENC-178; RN-M07-29). L'últim moviment es
desa a la sessió de qui l'ha fet; els permisos i les regles, a `photo_library`."""

from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from apps.core.permissions import permission_required

from . import media
from . import photo_library as library
from .models import MediaAsset, MediaFolder
from .photo_library_views import LIST, MOVED, NO_FOLDER, folder_choices


class MoveForm(forms.Form):
    photos = forms.ModelMultipleChoiceField(
        MediaAsset.objects.none(), to_field_name="key",
        error_messages={"required": gettext_lazy("Tria alguna foto.")},
    )  # fmt: skip
    folder = forms.ChoiceField(
        label=gettext_lazy("Mou les triades a"),
        error_messages={"required": gettext_lazy("Tria la carpeta on les vols moure.")},
    )

    def __init__(self, *args, photos, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["photos"].queryset = photos
        self.fields["folder"].choices = [("", _("Tria una carpeta")), *folder_choices()]


def _back(request):
    """Al llistat, a la carpeta on era. La cerca no: el text no va mai a l'adreça."""
    origin = request.POST.get("origen", "")
    known = origin in {value for value, _name in folder_choices()}
    return redirect(reverse(LIST) + (f"?carpeta={origin}" if known else ""))


@never_cache
@require_POST
@permission_required(media.PERMISSION, write=True)
def move_view(request):
    form = MoveForm(request.POST, photos=library.visible(request.user))
    if not form.is_valid():
        messages.error(request, " ".join(e for found in form.errors.values() for e in found))
        return _back(request)
    chosen = form.cleaned_data["folder"]
    folder = None if chosen == NO_FOLDER else get_object_or_404(MediaFolder, pk=chosen)
    before = library.move(form.cleaned_data["photos"], folder, actor=request.user)
    if before:
        request.session[MOVED] = {"before": before, "folder": folder and folder.pk}
    messages.success(
        request,
        ngettext("%(n)s foto moguda.", "%(n)s fotos mogudes.", len(before)) % {"n": len(before)},
    )
    return _back(request)


@never_cache
@require_POST
@permission_required(media.PERMISSION, write=True)
def undo_view(request):
    last = request.session.pop(MOVED, None)
    if last is None:
        messages.error(request, _("No hi ha res per desfer."))
        return _back(request)
    n = library.undo_move(last["before"], last["folder"], actor=request.user)
    text = ngettext("%(n)s foto torna a la seva carpeta.",
                    "%(n)s fotos tornen a la seva carpeta.", n) % {"n": n}  # fmt: skip
    left = len(last["before"]) - n
    if left:
        text += " " + ngettext(
            "%(n)s no, perquè algú l'ha moguda o retirada després.",
            "%(n)s no, perquè algú les ha mogudes o retirades després.", left,
        ) % {"n": left}  # fmt: skip
    messages.success(request, text)
    return _back(request)
