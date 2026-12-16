"""Pantalla del dashboard (T-M08-09; P-M08-A i B; RN-M08-05, 08, 09 i 11; CA-M08-01, 06, 08, 12
i 14).

- **Accés:** DB1 (`dashboard.view`); sense, «no trobat» (CA-M08-01). Només llegeix: cap escriptura
  a la base de dades (RN-M08-06, CA-M08-14). DB2 no té cap acció a la primera versió.
- **Període** (RN-M08-08): mes, trimestre, any natural o darrers 12 mesos, sempre el que conté
  avui i de mesos sencers (P-641); un valor no vàlid a l'adreça torna al per defecte, sense error.
- **Memòria cau** (RN-M08-09): les xifres d'un panell i un període, compartides per a tots els
  comptes durant `DASHBOARD_CACHE_SECONDS` (tècnic, entorn; M08-6). Només xifres, mai dades
  personals. Els enllaços es calculen per a cada compte: un bloc enllaça al detall només si el
  compte té el permís del mòdul, que el torna a comprovar (RN-M08-05, CA-M08-06).
- **Ordre i blocs amagats** del compte (T-M08-12, `layout.arrange`), sobre les xifres compartides.
- **Gràfics** (T-M08-11, CA-M08-11): cada desglossament és un gràfic de barres amb la taula
  alternativa (`_grafic_barres.html`, §6.30); el percentatge de cada barra, `percents`.
"""

import datetime

from django.conf import settings
from django.core.cache import cache
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.core import business_settings
from apps.core.permissions import has_perm, request_permissions, require_perm
from apps.members.models import MembershipType

from . import layout, panels, privacy
from .indicators import CATALOG, PANELS

VIEW = "dashboard.view"  # DB1
DEFAULT_PERIOD = "dashboard.default_period"
PERIODS = {
    "month": _("Aquest mes"),
    "quarter": _("Aquest trimestre"),
    "year": _("Aquest any"),
    "last_12_months": _("Darrers 12 mesos"),
}
BREAKDOWN_LABELS = {
    "joined": _("Altes"),
    "left": _("Baixes"),
    panels.MONTHLY: _("Inscripcions per mes"),
}
# La capçalera de les etiquetes a la taula alternativa; si no n'hi ha, «Categoria» (§6.30).
COLUMNS = {
    "joins_and_leaves": _("Mes"),
    "active_by_type": _("Tipus"),
    "weekly_enrolments": _("Setmana"),
    "department_income": _("Departament"),
    "department_expenses": _("Departament"),
    "grants_granted": _("Departament"),
    "treasury_balances": _("Compte"),
}
# Quan totes les files d'un desglossament queden amagades pels grups petits, una sola línia en lloc
# d'una fila «menys de N» per setmana o per mes (auditoria de disseny, P2).
ALL_HIDDEN = {"weekly_enrolments": _("Massa poques inscripcions per mostrar-les.")}


def _month_end(day: datetime.date) -> datetime.date:
    return (day.replace(day=28) + datetime.timedelta(days=4)).replace(day=1) - datetime.timedelta(
        days=1
    )


def bounds(period: str, today: datetime.date) -> tuple[datetime.date, datetime.date]:
    """El primer i el darrer dia del període que conté `today`, de mesos sencers (P-641)."""
    if period == "month":
        return today.replace(day=1), _month_end(today)
    if period == "quarter":
        first = today.replace(month=3 * ((today.month - 1) // 3) + 1, day=1)
        return first, _month_end(first.replace(month=first.month + 2))
    if period == "last_12_months":
        months = today.year * 12 + today.month - 1 - 11
        return datetime.date(months // 12, months % 12 + 1, 1), _month_end(today)
    return datetime.date(today.year, 1, 1), datetime.date(today.year, 12, 31)


def default_period() -> str:
    """`dashboard.default_period` (T-M08-10); un valor fora de la llista no hauria de passar."""
    value = business_settings.get(DEFAULT_PERIOD)
    return value if value in PERIODS else "year"


def _figures(panel, starts_on, ends_on):
    """(blocs, mida mínima, hora del càlcul), de la memòria cau compartida si hi són."""
    key = f"dashboard:{panel}:{starts_on:%Y%m%d}:{ends_on:%Y%m%d}"
    found = cache.get(key)
    if found is None:
        now = timezone.now()
        blocks = panels.panel(panel, starts_on, ends_on, now=now)
        found = (blocks, privacy.min_group_size(timezone.localdate(now)), now)
        cache.set(key, found, settings.DASHBOARD_CACHE_SECONDS)
    return found


def percents(values: list, top: int | None = None) -> list:
    """Xifres (None = amagada) → percentatge enter de 0 a 100 respecte a `top` (per defecte, la
    més gran), per a la llargada de la barra. Una amagada no té barra (None): la llargada en
    revelaria el valor. Una positiva té com a mínim 1, perquè es vegi que no és zero; una negativa
    (un saldo) té 0, perquè la barra no va cap a l'esquerra (P-832)."""
    if top is None:
        top = max((value for value in values if value is not None), default=0)
    return [
        None if value is None else max(1, round(value * 100 / top)) if value > 0 and top > 0 else 0
        for value in values
    ]


def _shown(cells) -> list:
    return [cell.value if cell.state == privacy.SHOWN else None for cell in cells.values()]


def _files(code, breakdown, min_size, type_names, top):
    """{clau: privacy.Cell} → [(etiqueta, xifra escrita, percentatge o None)] (§6.30)."""
    cells = breakdown.cells
    return [
        (_key_label(code, key, type_names, breakdown.label), panels.text(code, cell, min_size), pc)
        for (key, cell), pc in zip(cells.items(), percents(_shown(cells), top), strict=True)
    ]


def _key_label(code, key, type_names, label=""):
    if isinstance(key, datetime.date):
        if code == "weekly_enrolments" and label != panels.MONTHLY:
            return date_format(key, "SHORT_DATE_FORMAT")
        return date_format(key, "YEAR_MONTH_FORMAT")
    if code == "active_by_type":
        return type_names.get(key, key)
    return key


def _all_hidden(code, breakdown) -> str:
    cells = breakdown.cells.values()
    if cells and all(cell.state != privacy.SHOWN for cell in cells):
        return ALL_HIDDEN.get(code, "")
    return ""


def _panel_url(code) -> str:
    """El panell general és a /gestio/dashboard/, i només allà (auditoria de disseny, P2)."""
    if code == "general":
        return reverse("administration:dashboard")
    return reverse("administration:dashboard_panel", args=[code])


def _row(request, perms, block, min_size, type_names):
    indicator = CATALOG[block.code]
    link = ""
    if indicator.detail_permission and has_perm(
        request.user, indicator.detail_permission, permissions=perms
    ):
        link = reverse(indicator.detail_route)
    # Els gràfics d'una targeta (altes i baixes) comparteixen l'escala: el màxim de les visibles.
    top = max((v for b in block.breakdowns for v in _shown(b.cells) if v is not None), default=0)
    monthly = any(b.label == panels.MONTHLY for b in block.breakdowns)
    breakdowns = [
        {
            "id": f"bloc-{block.code}-{number}",  # únic a la pàgina
            "label": BREAKDOWN_LABELS.get(breakdown.label, ""),
            "files": _files(block.code, breakdown, min_size, type_names, top),
            "total": panels.text(block.code, breakdown.total, min_size),
            "all_hidden": _all_hidden(block.code, breakdown),
        }
        for number, breakdown in enumerate(block.breakdowns, 1)
    ]
    return {
        "code": block.code,
        # El títol diu l'agrupació de debò: per mes, «Inscripcions per mes» (auditoria, F16).
        "name": BREAKDOWN_LABELS[panels.MONTHLY] if monthly else indicator.name,
        "definition": indicator.definition,
        "help": indicator.help_text(),
        "unit": indicator.unit,
        "error": block.error,
        "value": None if block.breakdowns else panels.text(block.code, block.value, min_size),
        "breakdowns": breakdowns,
        "column": _("Mes") if monthly else COLUMNS.get(block.code, ""),
        # El títol del gràfic repetiria el de la targeta (també per mes, que ja el diu, P-833).
        "hide_title": len(breakdowns) == 1,
        "link": link,
    }


@never_cache
@require_GET
def dashboard_view(request, panel=None):
    require_perm(request, VIEW)
    if panel == "general":  # una sola adreça: /gestio/dashboard/general/ porta a /gestio/dashboard/
        query = request.GET.urlencode()
        return redirect(_panel_url(panel) + (f"?{query}" if query else ""))
    panel = panel or "general"
    if panel not in PANELS:
        raise Http404
    period = request.GET.get("periode")
    if period not in PERIODS:
        period = default_period()
    starts_on, ends_on = bounds(period, timezone.localdate())
    blocks, min_size, computed_at = _figures(panel, starts_on, ends_on)
    perms = request_permissions(request)
    type_names = dict(MembershipType.objects.values_list("code", "name"))
    context = {
        "tabs": [(code, name, _panel_url(code)) for code, name in PANELS.items()],
        "action": _panel_url(panel),
        "panel": panel,
        "panel_name": PANELS[panel],
        "periods": PERIODS,
        "period": period,
        "starts_on": starts_on,
        "ends_on": ends_on,
        "computed_at": computed_at,
        "blocks": [
            _row(request, perms, block, min_size, type_names)
            for block in layout.arrange(request.user, blocks).values()
        ],
    }
    return render(request, "dashboard/dashboard.html", context)
