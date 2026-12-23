"""Safata d'avisos (ENC-004; design-system §6.36): la mateixa vista a l'àrea del soci
(`core:notices`) i a l'administració (`administration:notices`). Sense permís propi: cada compte
només hi veu els seus avisos, i el middleware ja separa les dues entrades (decisions 015 i 018)."""

from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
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
    unread = [n.pk for n in items if n.read_at is None]
    return render(
        request,
        "core/avisos.html",
        {
            "base": "base_admin.html" if zone == ADMIN else "base.html",
            "notices": items,
            "unread": len(unread),
            "unread_ids": ",".join(map(str, unread)),
            "read_url": f"{zone}:notice_read",
            "read_all_url": f"{zone}:notices_read_all",
        },
    )


@require_POST
def notice_read_view(request, pk):
    """«Marca com a llegit» (un POST): obrir l'avís no ho fa. Només un avís del propi compte."""
    notices.mark_read(request.user, pk)
    zone = _zone(request)
    return redirect(f"{zone}:notices")


@require_POST
def notices_read_all_view(request):
    """«Marca-ho tot com a llegit» (ENC-059). La pàgina envia quins ensenyava, en un sol camp
    (el límit de camps d'un POST no hi compta): el que ha arribat després continua «Nou»."""
    sent = request.POST.get("avisos", "").split(",")
    pks = [int(pk) for pk in sent if pk.isdecimal() and len(pk) < 19]  # hi cap en un bigint
    notices.mark_all_read(request.user, pks)
    messages.success(request, _("Fet: tots els avisos que hi havia a la pàgina són llegits."))
    return redirect(f"{_zone(request)}:notices")
