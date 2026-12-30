"""Administració: els títols de les pestanyes obertes (ENC-155; P-96, RN-M01-110). Només POST amb
CSRF. Sense permís propi: cada títol el demana al servei de `page_titles`, amb el permís del
moment. Una pantalla que no existeix o que el compte no pot obrir s'omet, i la pestanya desapareix.
El títol pot portar un nom: no es desa enlloc, i la resposta tampoc a cap memòria cau."""

from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from apps.core.permissions import request_permissions

from . import internal_address

MAX_TABS = 30


@never_cache
@sensitive_post_parameters()
@require_POST
def titles_view(request):
    urls = list(dict.fromkeys(request.POST.getlist("url")))[:MAX_TABS]
    pages = internal_address.openable(
        urls, request.user, request_permissions(request), menu_label=True
    )
    tabs = [{"url": url, "title": page.title, "icon": page.icon} for url, page in pages.items()]
    return JsonResponse({"tabs": tabs, "pinned": []})
