"""Administració: la cerca global (ENC-153; RN-M01-110). Un fragment per a la finestra de «Cerca-ho
tot». Només per POST amb CSRF: el text no queda a l'adreça ni en cap registre, i la resposta no es
desa a cap memòria cau. Sense permís propi: cada font comprova el seu abans de consultar res."""

from django.shortcuts import render
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from apps.accounts import limits

from .. import business_settings, page_titles, search
from ..permissions import request_permissions

PER_MINUTE = "core.search_per_minute"  # VC-89
RECENT = 10


@never_cache
@sensitive_post_parameters()
@require_POST
def search_view(request):
    if not limits.start_search(request.user, business_settings.get(PER_MINUTE)):
        return render(request, "core/_cerca_estat.html", {"estat": "massa"}, status=429)
    permissions = request_permissions(request)
    text = request.POST.get("q", "").replace("\x00", "").strip()[: search.MAX_LENGTH]
    searched, groups = len(text) >= search.MIN_LETTERS, []
    if searched:
        groups = search.search(text, request.user, permissions)
    elif not text:
        paths = request.POST.getlist("recent")[:RECENT]
        if results := page_titles.for_paths(paths, request.user, permissions):
            groups = [{"label": _("Obertes fa poc"), "results": results}]
    return render(request, "core/_cerca_resultats.html", {"groups": groups, "searched": searched})
