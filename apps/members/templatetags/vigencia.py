"""Vigencia (T-DX-13; recurs a design/extern/; design-system §6.15): els dies que queden d'una quota
o d'una llicència sobre una regla, amb els dies d'avís marcats. El compte enrere el calcula el
servidor amb la data local (mai el rellotge del navegador) a partir de la data que ja dona el
servidor: «Pagada fins al» (070, P-71) o la caducitat de la llicència.

Els dies d'avís de la quota són els dels recordatoris (VC-02, l'ajust de la T-M01-32, els que van
abans del venciment o el mateix dia): no hi ha cap valor nou al codi. Els de la llicència, l'ajust
«Per renovar» (VC-41, `licences.to_renew_days`): la barra passa a avís quan el 06 diu «Per renovar»
(T-DX-105)."""

from django import template

from apps.core import business_settings

from .. import settings as member_settings
from ..fee_rules import local_today

register = template.Library()

# Escala del dibuix, no una regla de negoci: a partir de 60 dies la barra és plena. Si un dia d'avís
# és més llunyà, l'escala s'hi allarga.
WINDOW_DAYS = 60


def fee_warning_days() -> list[int]:
    offsets = member_settings.fee_reminder_offsets()
    return sorted({-offset for offset in offsets if offset <= 0}, reverse=True)


def licence_warning_days() -> list[int]:
    days = business_settings.get("licences.to_renew_days", local_today())
    return [days] if days and days > 0 else []


def in_fee_warning_window(until) -> bool:
    """A l'inici (T-DX-60), el compte enrere de la quota només surt des del primer dia d'avís
    (VC-02): el mateix llindar que posa la regla en avís. Sense dies d'avís, mai."""
    marks = fee_warning_days()
    return until is not None and bool(marks) and (until - local_today()).days <= marks[0]


def warning_days(kind) -> list[int]:
    return fee_warning_days() if kind == "quota" else licence_warning_days()


@register.inclusion_tag("members/_vigencia.html", takes_context=True, name="vigencia")
def vigencia_tag(context, until, kind="quota"):
    # T-DX-347: els dies d'avís es llegeixen una vegada per pàgina, no a cada fila d'una llista.
    cache, key = context.render_context, f"vigencia-{kind}"
    if until is not None and key not in cache:
        cache[key] = warning_days(kind)
    return vigencia(until, kind, cache.get(key))


def vigencia(until, kind="quota", marks=None):
    if until is None:
        return {"show": False}
    days = (until - local_today()).days
    marks = warning_days(kind) if marks is None else marks
    window = max([WINDOW_DAYS, *marks])
    if days < 0:
        level = "error"
    elif marks and days <= marks[0]:
        level = "avis"
    else:
        level = "ok"
    return {
        "show": True,
        "days": days,
        "ago": -days,
        "window": window,
        "bar": min(max(days, 0), window),
        "marks": [m for m in marks if m > 0],
        "level": level,
        "until": until,
        "kind": kind,
    }
