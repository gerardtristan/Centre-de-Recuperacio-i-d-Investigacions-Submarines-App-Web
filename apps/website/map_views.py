"""El mapa de la web a l'administració (ENC-176; `/gestio/web/mapa/`): la mateixa informació que el
dibuix, en dues taules, i les accions que s'hi fan, que mai no demanen arrossegar. Tot demana WP1a
(«Sí» o «per pàgina»); el menú, també WP9. `link_map` decideix què en veu cadascú."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from apps.core.permissions import has_perm, require_perm

from . import editor, link_map, menus, pages
from .editor_views import revision_of
from .models import MapLayout, Page

MAP = "administration:website_map"
DIGITS = 5  # límit tècnic: una targeta no es perd fora del dibuix (99.999 píxels)


def _map(request, status=200):
    layout = MapLayout.objects.filter(account=request.user).first()
    cards = link_map.build(request.user)
    for key, position in (layout.positions if layout else {}).items():
        if key in cards:
            cards[key].position = position
    rows = [(cards[link.source], link, cards.get(link.target))
            for card in cards.values() for link in card.links]  # fmt: skip
    context = {
        "cards": cards.values(),
        "rows": rows,
        "broken": sum(link.broken for _card, link, _target in rows),
        "external": sum(card.external for card in cards.values()),
        "can_menu": has_perm(request.user, menus.PERMISSION, write=True),  # WP9
        "placed": bool(layout),
    }
    return render(request, "website/admin/site_map.html", context, status=status)


def _refused(request, text: str, status=400):
    messages.error(request, text)
    return _map(request, status)


@never_cache
@require_GET
def map_view(request):
    require_perm(request, pages.PERMISSION, write=True)
    return _map(request)


@never_cache
@require_POST
def menu_view(request):
    """Afegeix una pàgina al final del menú principal (WP9)."""
    require_perm(request, pages.PERMISSION, write=True)
    menus.require(request.user)
    number = request.POST.get("page", "")
    page = link_map.visible(request.user).filter(pk=number if number.isdecimal() else 0).first()
    if page is None:
        return _refused(request, _("Tria una pàgina de la llista."))
    try:
        menus.add_page(page, actor=request.user)
    except ValidationError as error:
        return _refused(request, " ".join(error.messages))
    text = _("«%(title)s» és al final del menú. Si és publicada, ja s'hi veu.")
    messages.success(request, text % {"title": page.title})
    return redirect(MAP)


@never_cache
@require_POST
def button_view(request, pk):
    """Canvia on porta un botó, a l'esborrany de la seva pàgina i sense tocar-ne el text."""
    page = get_object_or_404(Page, pk=pk)
    pages.require(request.user, page)  # «no trobat» també fora de l'abast (CA-M07-29)
    slug = request.POST.get("to", "").strip().strip("/")
    offered = link_map.visible(request.user).exclude(status=Page.Status.RETIRED)
    target = offered.filter(slug=slug).first()
    if target is None:
        return _refused(request, _("Tria una pàgina de la llista: no s'ha desat res."))
    try:
        place = editor.parse_place(request.POST.get("place", ""))
        editor.change(
            request,
            page,
            lambda blocks: link_map.with_target(
                blocks, place, request.POST.get("field", ""), f"/{target.slug}/"
            ),
            revision=revision_of(request),
        )
    except (ValueError, IndexError):
        return _refused(request, _("Aquest botó ja no hi és: no s'ha desat res."), 409)
    except ValidationError as error:
        conflict = isinstance(error, pages.DraftConflict)
        return _refused(request, " ".join(error.messages), 409 if conflict else 400)
    text = _("El botó de «%(page)s» porta a «%(target)s», a l'esborrany. Publica la pàgina perquè "
             "es vegi a la web.")  # fmt: skip
    messages.success(request, text % {"page": page.title, "target": target.title})
    return redirect(MAP)


@never_cache
@require_POST
def place_view(request):
    """On deixa el compte una targeta (`card`, `x`, `y`) o, amb `reset`, cap posició desada."""
    require_perm(request, pages.PERMISSION, write=True)
    if "reset" in request.POST:
        MapLayout.objects.filter(account=request.user).delete()
        return redirect(MAP)
    key, position = request.POST.get("card", ""), [request.POST.get(axis, "") for axis in "xy"]
    if not all(n.isdecimal() and len(n) <= DIGITS for n in position):
        return HttpResponseBadRequest()
    if not link_map.is_card(request.user, key):
        return HttpResponseBadRequest()
    with transaction.atomic():
        MapLayout.objects.get_or_create(account=request.user)
        layout = MapLayout.objects.select_for_update().get(account=request.user)
        layout.positions[key] = [int(n) for n in position]
        layout.save(update_fields=["positions"])
    return HttpResponse(status=204)
