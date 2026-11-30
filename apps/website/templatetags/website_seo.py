"""Adreça canònica de les pantalles públiques (T-M07-24): el domini de la plataforma i el camí,
sense la consulta (una cerca o un paràmetre no fan una pàgina nova)."""

from django import template
from django.conf import settings

register = template.Library()


@register.simple_tag(takes_context=True)
def canonical_url(context):
    return settings.PUBLIC_SITE_URL + context["request"].path
