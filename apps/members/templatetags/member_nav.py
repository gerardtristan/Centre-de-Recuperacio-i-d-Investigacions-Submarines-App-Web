"""Navegació de l'àrea del soci (T-DX-59; sistema de disseny §6.12): dues preguntes petites que
la plantilla no pot fer sola. Amagar una entrada no és cap control: cada vista ho torna a
comprovar."""

from django import template
from django.urls import NoReverseMatch, reverse

from apps.core.models import Charge
from apps.core.under_construction import can_see

from .. import cards, navigation
from ..models import AnnualFee

register = template.Library()


@register.simple_tag(takes_context=True)
def preview_url(context, name):
    """L'adreça d'una pantalla «En construcció» si existeix i qui mira la pot veure; si no, ""."""
    try:
        url = reverse(name)
    except NoReverseMatch:
        return ""
    return url if can_see(context["request"]) else ""


@register.simple_tag(takes_context=True)
def pending_fee(context):
    """Si el soci de la sessió té alguna quota pendent, només les seves: "pay", per pagar, o
    "review", si totes tenen un pagament «a revisar» (MAN-65). Si no, ""."""
    from apps.payments.checkout import under_review  # el 05b importa el 01

    user = context.get("user")
    if not getattr(user, "is_authenticated", False) or getattr(user, "kind", None) != "personal":
        return ""  # el compte d'administrador no és la porta del soci (decisions 015 i 018)
    pending = set(
        AnnualFee.objects.filter(
            member__person_id=user.person_id, charge__status=Charge.Status.PENDING
        ).values_list("charge", flat=True)
    )
    if not pending:
        return ""
    return "pay" if pending - set(under_review(pending)) else "review"


@register.simple_tag
def may_request_new_card(member):
    """«Demana un carnet nou», amb la mateixa regla que la pàgina del carnet (`cards`). `member`
    és el soci de la sessió (`user.person.member`); la vista ho torna a comprovar en demanar-lo."""
    return bool(member) and cards.may_request_new_card(cards.load_member(member.pk))


@register.simple_tag(takes_context=True)
def member_navigation(context):
    """T-DX-238: la llista única dels tres menús del soci (`apps/members/navigation.py`), una
    vegada per petició."""
    request = context["request"]
    if not hasattr(request, "_cris_member_nav"):
        request._cris_member_nav = navigation.build(request)
    return request._cris_member_nav
