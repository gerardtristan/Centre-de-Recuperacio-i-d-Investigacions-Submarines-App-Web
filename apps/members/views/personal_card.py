"""El meu carnet, amb el compte personal (T-M01-19; P13, P-M01-E pas 2; RN-M01-18 a RN-M01-21).

Tot surt de la persona de la sessió: la ruta no porta cap identificador. Sense soci, «no trobat»
(P13, «propi si és soci»), com les quotes (T-M01-16).

Darrere del carnet (Q-065 de la 072): el contingut del wireframe aprovat (tipus, alta, quota,
llicència i text legal). Un exempt per edat té el carnet vàlid fins al 31/12 de l'últim any
exempt (Q-002).

Decisió 079 (RN-M01-85 i 92):
- **QR:** es torna a calcular a cada visita amb la clau del servidor (`cards.qr_svg`) i porta
  l'adreça de verificació pública. El testimoni no es desa ni surt al registre. La resposta és
  `no-store` (`never_cache`); la còpia sense connexió la desa el service worker (CA-M01-17).
- **PDF:** la impressió del navegador («Desa com a PDF»), amb estils d'impressió; cap generador
  al servidor.
- **Carnet nou a petició del soci** (RN-M01-25): POST a `card_renew`; revoca l'actual i n'emet
  un amb una versió nova. També serveix quan el QR ja no es pot mostrar (carnet anterior a la
  079 o clau retirada) o quan la secretaria l'ha revocat. Amb un carnet vigent, demana la
  casella «Entenc que el carnet actual deixarà de valer» (decisió 119, punts 1 i 2).
"""

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .. import cards, physical_cards, services
from .. import settings as member_settings
from ..cards import CardNotAllowed
from ..fee_rules import local_today
from .personal import _own_member_or_404


@never_cache
@require_GET
def card_view(request):
    member = _own_member_or_404(request)
    loaded = cards.load_member(member.pk)
    card = cards.active_card(loaded)
    today = local_today()
    svg = cards.qr_svg(card)
    years = cards.years_of_membership(loaded, today)
    classic = member_settings.classic_member_years()  # VC-04: 0, sense insígnia
    context = {
        "member": loaded,
        "person": loaded.person,
        "card": card,
        "validity": cards.validity(loaded, card, today) if card else None,
        "years": years,
        # RN-M01-23: mai amb una data d'alta aproximada.
        "classic": bool(classic)
        and years is not None
        and not loaded.joined_on_is_approximate
        and years >= classic,
        "card_back_text": member_settings.card_back_text(),  # VC-03
        "exempt": cards.is_exempt(loaded),
        "licence": services.licence_record(loaded.person),
        # SVG generat pel servidor (qrcode), sense cap dada escrita per l'usuari.
        "qr_svg": mark_safe(svg) if svg else "",  # noqa: S308
        "can_request": cards.may_request_new_card(loaded),
        "offline_copy_days": cards.OFFLINE_COPY_DAYS,
        "club_tax_id": settings.CLUB_TAX_ID,
        "card_number": physical_cards.card_number(card),  # decisió 119: amb l'interruptor
    }
    return render(request, "members/personal_card.html", context)


@never_cache
@require_POST
def card_renew_view(request):
    """Carnet nou a petició del soci (RN-M01-25): només el del soci de la sessió."""
    member = _own_member_or_404(request)
    # Decisió 119 (punt 1): amb un carnet vigent, cap carnet nou sense la casella marcada.
    if request.POST.get("entenc") != "1" and cards.active_card(cards.load_member(member.pk)):
        messages.error(
            request,
            _("Per demanar un carnet nou, marca «Entenc que el carnet actual deixarà de valer»."),
        )
        return redirect("members:card")
    try:
        cards.request_new_card(member, by=request.user, request=request)
    except CardNotAllowed as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Tens un carnet nou. El codi QR de l'anterior ja no és vàlid."))
        # Decisió 119 (punt 4): primer el digital; després, la tria del físic si es pot.
        if physical_cards.can_order(cards.load_member(member.pk)):
            return redirect("members:card_physical")
    response = redirect("members:card")
    response.status_code = 303
    return response


@never_cache
@require_http_methods(["GET", "POST"])
def card_physical_view(request):
    """Decisió 119 (punt 4): «Només digital» o «També físic» per al carnet vigent del soci de la
    sessió. Sense oferta (interruptor apagat o preu 0) o ja demanat, «no trobat»."""
    member = _own_member_or_404(request)
    loaded = cards.load_member(member.pk)
    if not physical_cards.can_order(loaded):
        raise Http404
    if request.method == "POST":
        try:
            created = physical_cards.order(member, by=request.user, request=request)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            return redirect("payments:charge", created.charge_id)
    card = cards.active_card(loaded)
    context = {"offer": physical_cards.offer(), "card_number": physical_cards.card_number(card)}
    return render(request, "members/personal_card_physical.html", context)
