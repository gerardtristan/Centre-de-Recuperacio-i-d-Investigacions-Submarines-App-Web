"""{% ordena "nom" _("Soci") %}: la capçalera d'una columna que ordena el llistat (ENC-120; sistema
de disseny §6.37 b). El primer clic ordena de menys a més; el segon, de més a menys."""

from django import template

register = template.Library()


@register.inclusion_tag("core/_llistat_capcalera.html", takes_context=True)
def ordena(context, key, label, classes=""):
    order = context["listing"].order
    current = {key: "ascending", f"-{key}": "descending"}.get(order)
    return {
        "key": key,
        "label": label,
        "classes": classes,
        "current": current,
        "value": f"-{key}" if current == "ascending" else key,
    }
