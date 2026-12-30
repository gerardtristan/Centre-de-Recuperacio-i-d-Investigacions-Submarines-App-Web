"""«Quant triga cada tràmit» (ENC-173, Lapso; decisió 134): on s'encallen les coses. El càlcul és a
`core.durations` i els casos els dona el servei de lectura de cada mòdul (RN-M08-04).

Per a cada tràmit, el temps habitual (la mediana), el del 10 % que més triga i l'etapa que el frena;
els oberts, a part. Amb menys casos que `dashboard.duration_min_cases` (VC-93), cap mitjana ni cap
repartiment: «Encara n'hi ha pocs». Cap dada personal: només dies i recomptes (RN-M08-01). Cada
enllaç als oberts demana el permís del seu mòdul, que el torna a comprovar (RN-M08-05)."""

from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urlencode

from django.urls import reverse
from django.utils.formats import number_format
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from apps.activities.durations import homologation_cases, leave_cases
from apps.core import business_settings
from apps.core.durations import Timing, charge_cases, summary
from apps.core.permissions import has_perm
from apps.licences.durations import licence_cases
from apps.members.durations import join_cases

MIN_CASES = "dashboard.duration_min_cases"  # VC-93


@dataclass(frozen=True)
class Procedure:
    name: Promise
    stages: tuple[Promise, ...]  # el que s'espera a cada etapa
    read: Callable  # (starts_on, ends_on) → `Cases`
    links: tuple  # els oberts: (permís, ruta, filtres, text)


@dataclass(frozen=True)
class Result:
    """Només xifres: és el que va a la memòria cau compartida."""

    code: str
    total: Timing
    stages: tuple[Timing, ...]
    slowest: int | None
    open: int


PROCEDURES = {
    "join": Procedure(
        _("Alta de soci"), (_("Aprovació"), _("Pagament de la quota")), join_cases,
        (
            ("members.requests.view", "administration:join_requests", {},
             _("Sol·licituds per revisar")),
            ("members.list", "administration:members_list", {"estat": "pending"},
             _("Socis pendents de pagar")),
        ),
    ),
    "licence": Procedure(
        _("Llicència"), (_("Pagament i tramitació"), _("Resposta de la federació")), licence_cases,
        (
            ("licences.list", "administration:licences", {"estat": "paid"},
             _("Pagades, per tramitar")),
            ("licences.list", "administration:licences", {"estat": "filed"}, _("Tramitades")),
        ),
    ),
    "homologation": Procedure(
        _("Homologació"), (_("Enviament a la federació"), _("Resposta de la federació")),
        homologation_cases,
        (("activities.filings.manage", "administration:filings", {}, _("Tramitacions obertes")),),
    ),
    "payment": Procedure(
        _("Cobrament"), (_("Pagament"),), charge_cases,
        (("treasury.view", "administration:treasury_aging", {}, _("Pendents per antiguitat")),),
    ),
    "leave": Procedure(
        _("Baixa d'una activitat"), (_("Resposta"),), leave_cases,
        (
            ("activities.leave_requests.decide", "administration:leave_requests", {},
             _("Baixes per respondre")),
        ),
    ),
}  # fmt: skip

# Les franges del gràfic: (darrer dia, text). Només presentació: la mediana surt dels dies exactes.
BANDS = (
    (0, _("El mateix dia")), (3, _("D'1 a 3 dies")), (7, _("De 4 a 7 dies")),
    (14, _("De 8 a 14 dies")), (30, _("De 15 a 30 dies")), (None, _("Més de 30 dies")),
)  # fmt: skip


def results(starts_on, ends_on) -> tuple[Result, ...]:
    min_cases = business_settings.get(MIN_CASES)
    found = []
    for code, procedure in PROCEDURES.items():
        cases = procedure.read(starts_on, ends_on)
        total, stages, slowest = summary(cases, min_cases)
        found.append(Result(code, total, tuple(stages), slowest, cases.open))
    return tuple(found)


def days_text(days) -> str:
    """«1 dia», «3 dies», «2,5 dies»."""
    text = number_format(days, 0 if days == int(days) else 1)
    return ngettext("%(n)s dia", "%(n)s dies", 1 if days == 1 else 2) % {"n": text}


def _bands(timing) -> list[tuple]:
    """[(franja, casos)], cada cas a una sola franja."""
    found, start = [], 0
    for last, label in BANDS:
        n = sum(n for d, n in timing.days.items() if d >= start and (last is None or d <= last))
        found.append((label, n))
        start = 0 if last is None else last + 1
    return found


def rows(results, account, perms, percents) -> list[dict]:
    """El que pinta `dashboard/_tramits.html` per a aquest compte."""
    found = []
    for result in results:
        procedure, total = PROCEDURES[result.code], result.total
        known = total.median is not None
        stages = []
        for number, (name, stage) in enumerate(zip(procedure.stages, result.stages, strict=False)):
            if stage.median is None:
                continue
            bands = _bands(stage)
            counts = [n for _label, n in bands]
            stages.append({
                "id": f"tramit-{result.code}-{number + 1}",
                "name": name,
                "median": days_text(stage.median),
                "slowest": number == result.slowest,
                "cases": stage.cases,
                "files": [
                    (label, str(n), percent)
                    for (label, n), percent in zip(bands, percents(counts), strict=True)
                ],
            })  # fmt: skip
        found.append({
            "code": result.code,
            "name": procedure.name,
            "cases": total.cases,
            "median": days_text(total.median) if known else None,
            "slow": days_text(total.slow) if known else None,
            "slowest": procedure.stages[result.slowest] if result.slowest is not None else None,
            "open": result.open,
            "stages": stages,
            "links": [
                (reverse(route) + (f"?{urlencode(filters)}" if filters else ""), label)
                for permission, route, filters, label in procedure.links
                if has_perm(account, permission, permissions=perms)
            ],
        })  # fmt: skip
    return found
