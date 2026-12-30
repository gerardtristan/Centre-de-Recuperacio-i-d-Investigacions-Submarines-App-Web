"""Textos d'ajuda editables de les pantalles (T-M00-08e; `apps/core/texts.py`)."""

from django import template

from .. import dates, texts

register = template.Library()


@register.simple_tag
def text_ajuda(key):
    """La pregunta (del codi) i la resposta vigent (l'editada o la per defecte) d'un plafó
    «Ajuda». Es fa servir amb `as` i la plantilla l'escapa: és text pla."""
    return {"question": texts.HELP[key].question, "text": texts.current(key)}


@register.simple_tag
def camp_data(name, field_id, label, value="", **attrs):
    """El camp de data comú (ENC-170) en un formulari escrit a mà; l'etiqueta va a la plantilla."""
    attrs = {key.replace("_", "-"): text for key, text in attrs.items()}  # aria_invalid
    return dates.DateInput(label).render(name, value, {"id": field_id, **attrs})
