"""Administració: les pestanyes (ENC-155 i ENC-156; P-96, RN-M01-110). Només POST amb CSRF, i la
resposta és JSON. Sense permís propi: el títol de cada pantalla demana el permís del moment, i cada
compte només fixa les seves. La resposta pot portar noms: no es desa a cap memòria cau."""

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from apps.core.permissions import request_permissions

from . import internal_address, tabs


def _pinned(request) -> list[dict]:
    return tabs.pinned(request.user, request_permissions(request))


@never_cache
@sensitive_post_parameters()
@require_POST
def titles_view(request):
    """Els títols de les obertes i, a part, les fixades."""
    urls = list(dict.fromkeys(request.POST.getlist("url")))[: tabs.MAX_TABS]
    found = tabs.titles(urls, request.user, request_permissions(request))
    return JsonResponse({"tabs": found, "pinned": _pinned(request)})


@never_cache
@sensitive_post_parameters()
@require_POST
def pin_view(request):
    """`pinned=1` la fixa i `0` la deixa anar. Torna totes les fixades."""
    address = internal_address.clean(request, request.POST.get("url", ""))
    if request.POST.get("pinned") == "1":
        try:
            tabs.pin(request.user, request_permissions(request), address)
        except ValidationError as error:
            return JsonResponse({"error": " ".join(error.messages)}, status=400)
    else:
        tabs.unpin(request.user, address)
    return JsonResponse({"pinned": _pinned(request)})


@never_cache
@sensitive_post_parameters()
@require_POST
def order_view(request):
    """L'ordre sencer de les fixades que surten (`url` repetit)."""
    sent = request.POST.getlist("url")[: tabs.MAX_TABS]
    tabs.reorder(request.user, [internal_address.clean(request, url) for url in sent])
    return JsonResponse({"pinned": _pinned(request)})
