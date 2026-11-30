"""Adreça canònica de les pantalles públiques (T-M07-24): el domini de la plataforma i el camí,
sense la consulta (una cerca no fa una pàgina nova), tret del número de pàgina d'un llistat."""

from django import template
from django.conf import settings

register = template.Library()


@register.simple_tag(takes_context=True)
def canonical_url(context, page=1):
    url = settings.PUBLIC_SITE_URL + context["request"].path
    return f"{url}?pagina={page}" if page > 1 else url
