"""La pantalla «Fes-la servir a…» (ENC-178; RN-M07-29). Només ofereix les destinacions que el compte
pot canviar; `photo_placing` ho torna a comprovar."""

import uuid

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities import photo_folders
from apps.activities import public as activities

from . import blocks as catalog
from . import media
from . import photo_library as library
from . import photo_placing as placing
from .models import ActivityPhoto


def _photo(ref: str, account):
    """El nom de la foto, si el compte la pot veure a la biblioteca."""
    pk = catalog.activity_photo(ref)
    if pk:
        library.require_open(account)
        photo = activities.publishable_photo(pk)
    else:
        try:
            photo = library.visible(account).filter(key=uuid.UUID(ref)).first()
        except ValueError:
            photo = None
    if photo is None:
        raise Http404
    return photo


def _destinations(ref: str, account) -> list[dict]:
    found = [
        {"kind": "pagina", "label": _("Una pàgina"), "button": _("Posa-la a la pàgina"),
         "help": _("Va al final de l'esborrany: després la pots moure. No es publica res."),
         "choices": [(p.pk, p.title) for p in placing.pages_for(account)]},
    ]  # fmt: skip
    if not catalog.activity_photo(ref):
        has_photo = set(ActivityPhoto.objects.values_list("activity_ref", flat=True))
        found += [
            {"kind": "noticia", "label": _("Una notícia"), "button": _("Posa-la a la notícia"),
             "help": _("Si ja en té una, la canvia. Si és publicada, es veu de seguida."),
             "choices": [(n.pk, _marked(n.title, n.image_id)) for n in placing.news_for(account)]},
            {"kind": "activitat", "label": _("Una sortida o un curs"),
             "button": _("Posa-la a l'activitat"),
             "help": _("Surt amb l'activitat a la web, mentre hi és. Si ja en té una, la canvia."),
             "choices": [(a.pk, _marked(f"{a.title} · {a.starts_on:%d/%m/%Y}", a.pk in has_photo))
                         for a in photo_folders.targets(account)]},
        ]  # fmt: skip
    return [destination for destination in found if destination["choices"]]


def _marked(title: str, has_photo) -> str:
    return _("%(title)s (ja té foto)") % {"title": title} if has_photo else title


def _place(request, ref: str) -> str:
    """Fa el que demana el formulari i torna l'adreça on es veu el resultat."""
    kind, pk = request.POST.get("desti"), request.POST.get("pk", "")
    if not pk.isdecimal() or len(pk) > 18:
        raise ValidationError(_("Tria on la vols posar."))
    if kind == "pagina":
        page, index = placing.in_page(request, ref, pk)
        messages.success(request, _("Foto posada al final de l'esborrany."))
        return reverse("administration:website_page_editor", args=[page.pk]) + f"?bloc={index}"
    if kind == "noticia":
        item = placing.in_news(request.user, ref, pk)
        messages.success(request, _("Foto posada a la notícia «%(t)s».") % {"t": item.title})
    elif kind == "activitat":
        item = placing.in_activity(request.user, ref, pk)
        messages.success(request, _("Foto posada a l'activitat «%(t)s».") % {"t": item.title})
    elif kind == "treu":
        item = placing.out_of_activity(request.user, ref, pk)
        messages.success(request, _("Foto treta de l'activitat «%(t)s».") % {"t": item.title})
    else:
        raise Http404
    return request.path


@never_cache
@require_http_methods(["GET", "POST"])
def use_view(request, ref):
    photo, error = _photo(ref, request.user), None
    if request.method == "POST":
        try:
            return redirect(_place(request, ref))
        except ValidationError as failed:
            error = " ".join(failed.messages)
    usable = media.usable(ref)
    placed = ActivityPhoto.objects.none()
    if not catalog.activity_photo(ref):
        placed = ActivityPhoto.objects.filter(photo__key=ref)
    context = {
        "ref": ref, "photo": photo, "error": error, "usable": usable,
        "destinations": _destinations(ref, request.user) if usable else [],
        "placed": photo_folders.manageable(request.user).filter(
            pk__in=list(placed.values_list("activity_ref", flat=True))
        ),
    }  # fmt: skip
    return render(request, "website/admin/library_use.html", context, status=400 if error else 200)
