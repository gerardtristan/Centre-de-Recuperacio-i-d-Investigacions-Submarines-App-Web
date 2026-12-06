"""Menú de la web pública (T-M07-21): `{% load website_menu %}{% menu_public %}` pinta
`website/_menu_public.html` amb el menú desat (`menus.public_menu`) i la capçalera vigent
(`chrome`); `{% chrome_public %}` pinta el peu desat i el menú del peu (`website/_chrome_peu.html`,
T-DX-176). La capçalera i el peu públics els inclouen (DISSENY, T-DX-170)."""

from django import template

from .. import menus

register = template.Library()


@register.inclusion_tag("website/_menu_public.html", takes_context=True)
def menu_public(context):
    return {
        "menu": menus.public_menu(),
        "chrome": menus.current_chrome(),
        "current": getattr(context.get("request"), "path", ""),
    }


@register.inclusion_tag("website/_chrome_peu.html")
def chrome_public():
    footer = menus.public_menu(menus.FOOTER)
    return {"chrome": menus.current_chrome(), "links": footer["links"] + footer["more"]}
