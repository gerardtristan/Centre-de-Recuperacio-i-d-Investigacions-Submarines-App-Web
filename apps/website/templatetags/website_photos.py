"""La foto de la biblioteca que surt amb una activitat a la web (ENC-178; RN-M07-29):
`{% foto_activitat activity.pk as foto %}` dona la `Image` del renderitzador, o res si no en té, si
ara no es pot publicar o amb les imatges apagades."""

from django import template

from ..render import activity_photos

register = template.Library()


@register.simple_tag
def foto_activitat(pk):
    return activity_photos([pk]).get(pk)
