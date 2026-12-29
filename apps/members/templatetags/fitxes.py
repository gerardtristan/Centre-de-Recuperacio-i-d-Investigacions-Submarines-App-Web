"""ENC-122 (decisió 134, lot A): tot nom porta a la seva fitxa.

`{% persona p %}` pinta el nom d'una persona enllaçat a la fitxa de soci si el compte la pot obrir
(P4, «Socis: llista») o, si no és sòcia, a la de no soci (P24; ENC-138); si no, el nom en text i cap
identificador a l'HTML. Tampoc no s'enllaça qui no té fitxa (`non_members.has_file`).
Una persona anonimitzada surt amb la seva referència («A-NNNN») i mai amb enllaç. Amb un segon
argument, el text que es veu és aquell (p. ex. «Cognoms, Nom» en un llistat ordenat per cognoms).
`{% activitat a %}` fa el mateix amb el títol d'una activitat i la seva fitxa (AC7).
`{% concepte c %}` és el concepte d'un càrrec; sense P4, el del carnet físic no porta el número de
soci (P-1295).

L'enllaç és un ajut, no el control: la fitxa torna a comprovar el permís. Els permisos surten de
`request_permissions`, que els calcula una vegada per petició. Si la persona és sòcia es mira amb
`person.member`: el llistat l'ha de portar carregat (`select_related`), o hi ha una consulta per
fila."""

from django import template
from django.urls import reverse
from django.utils.html import format_html

from apps.core.models import Person
from apps.core.permissions import has_perm, request_permissions

from .. import non_members, physical_cards, roster
from ..permissions import P24

register = template.Library()

ACTIVITY = "activities.manage"  # AC7: el permís que demana la fitxa de l'activitat


def _can(context, code) -> bool:
    request = context.get("request")
    return request is not None and has_perm(
        request.user, code, permissions=request_permissions(request)
    )


def _link(url_name, pk, text):
    return format_html('<a href="{}">{}</a>', reverse(url_name, args=[pk]), text)


@register.simple_tag(takes_context=True)
def persona(context, person, text=None):
    if person.status == Person.Status.ANONYMISED:
        return str(person)  # la referència, encara que el llistat porti un altre text
    sees_members, sees_others = _can(context, roster.LIST), _can(context, P24)
    if sees_members or sees_others:
        member = getattr(person, "member", None)
        if member and sees_members:
            return _link("administration:member_detail", member.pk, text or person)
        if not member and sees_others and non_members.has_file(context["request"], person):
            return _link("administration:non_member_detail", person.pk, text or person)
    return text or str(person)


@register.simple_tag(takes_context=True)
def activitat(context, activity):
    if _can(context, ACTIVITY):
        return _link("administration:activity_detail", activity.pk, activity.title)
    return activity.title


@register.simple_tag(takes_context=True)
def concepte(context, charge):
    return physical_cards.shown_concept(charge, _can(context, roster.LIST))
