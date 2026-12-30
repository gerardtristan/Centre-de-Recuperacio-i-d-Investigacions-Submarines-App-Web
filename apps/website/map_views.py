"""El mapa de la web a l'administració (ENC-176; `/gestio/web/mapa/`): la mateixa informació que el
dibuix, en dues taules. Demana WP1a («Sí» o «per pàgina»); `link_map` decideix què en veu
cadascú."""

from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.core.permissions import require_perm

from . import link_map, pages


@never_cache
@require_GET
def map_view(request):
    require_perm(request, pages.PERMISSION, write=True)
    cards = link_map.build(request.user)
    rows = [(cards[link.source], link, cards.get(link.target))
            for card in cards.values() for link in card.links]  # fmt: skip
    context = {
        "cards": cards.values(),
        "rows": rows,
        "broken": sum(link.broken for _card, link, _target in rows),
        "external": sum(card.external for card in cards.values()),
    }
    return render(request, "website/admin/site_map.html", context)
