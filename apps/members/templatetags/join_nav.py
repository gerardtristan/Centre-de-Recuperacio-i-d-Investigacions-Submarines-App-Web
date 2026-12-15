"""Accions de la capçalera pública (T-DX-244; auditoria T-DX-220, P2 «Web pública»): «Entra» i
«Fes-te soci» per a qui no ha entrat. Fora de l'entrada i de l'administració (té la seva entrada,
separada), i «Fes-te soci» només si el formulari es pot fer servir (els textos legals vigents).
Amagar l'enllaç no és cap control: la vista ho torna a comprovar."""

from django import template

from apps.members import join

register = template.Library()

WITHOUT_ACTIONS = ("accounts", "administration")


@register.simple_tag(takes_context=True)
def public_actions(context):
    match = getattr(context.get("request"), "resolver_match", None)
    if match is not None and match.app_name in WITHOUT_ACTIONS:
        return {}
    on_join = match is not None and match.view_name == "members:join"
    return {"login": True, "join": not on_join and join.current_texts() is not None}
