"""Safata d'avisos (ENC-004; design-system §6.36): la mateixa vista a l'àrea del soci
(`core:notices`) i a l'administració (`administration:notices`). Sense permís propi: cada compte
només hi veu els seus avisos, i el middleware ja separa les dues entrades (decisions 015 i 018)."""

from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .. import notices

ADMIN = "administration"


def _zone(request):
    return ADMIN if request.resolver_match.namespace == ADMIN else "core"


@never_cache
@require_GET
def notices_view(request):
    zone = _zone(request)
    items = list(notices.for_account(request.user))
    return render(
        request,
        "core/avisos.html",
        {
            "base": "base_admin.html" if zone == ADMIN else "base.html",
            "notices": items,
            "unread": sum(1 for n in items if n.read_at is None),
            "read_url": f"{zone}:notice_read",
        },
    )


@require_POST
def notice_read_view(request, pk):
    """«Marca com a llegit» (un POST): obrir l'avís no ho fa. Només un avís del propi compte."""
    notices.mark_read(request.user, pk)
    zone = _zone(request)
    return redirect(f"{zone}:notices")
