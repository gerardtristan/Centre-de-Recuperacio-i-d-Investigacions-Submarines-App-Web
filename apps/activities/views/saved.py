"""«Guardades» (ENC-167; `saved.py`): àrea personal, sempre de la persona del compte personal. Amb
el compte d'administrador, «no trobat»."""

from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from apps.members.templatetags.member_notices import session_person

from .. import public, saved
from . import see_other


def _person(request):
    person = session_person({"user": request.user})
    if person is None:
        raise Http404
    return person


@never_cache
@require_GET
def saved_view(request):
    return render(request, "activities/saved.html", {"rows": saved.saved_list(_person(request))})


@never_cache
@require_POST
def save_view(request, pk):
    """`accio`: «guarda» o «treu». Amb HTMX, 204; si no, torna a la pantalla que diu `des_de`."""
    person, action = _person(request), request.POST.get("accio")
    if action == "guarda":
        try:
            saved.save(person, pk)
        except public.NotFound as error:
            raise Http404 from error
    elif action == "treu":
        saved.remove(person, pk)
    else:
        raise Http404
    if request.headers.get("HX-Request"):
        return HttpResponse(status=204)
    origin = request.POST.get("des_de")
    if origin == "fitxa" and public.public_pks([pk]):
        return see_other("activities:public_detail", pk)
    return see_other("activities:public_list" if origin == "llista" else "activities:saved")


@never_cache
@require_POST
def take_over_view(request):
    """Les del navegador, en `id`. Sempre 204: no diu quines s'han guardat."""
    person = _person(request)
    pks = [int(raw) for raw in request.POST.getlist("id") if raw.isdecimal() and len(raw) < 19]
    saved.take_over(person, pks)
    return HttpResponse(status=204)
