"""Quant triga cada tràmit (ENC-173, Lapso; decisió 134): el càlcul, comú a tots els mòduls. Cada
mòdul en dona els casos amb un servei de lectura (`members.durations`, `licences.durations`…).

- Un cas són els moments per on ha passat, en ordre; `None` si s'ha saltat aquella etapa. Una etapa
  va del darrer moment conegut al seu: la saltada no compta, i no hi ha mai temps negatius.
- Els dies són els del calendari en l'hora del club: de dilluns a la nit a dimarts al matí, 1.
- Cap dada personal: només moments."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil
from statistics import median

from django.db.models import Max, Q
from django.utils import timezone

from .models import Charge


@dataclass(frozen=True)
class Cases:
    finished: Sequence[tuple]  # els acabats dins del període, amb els moments
    open: int  # els que avui encara no s'han acabat


@dataclass(frozen=True)
class Timing:
    cases: int
    days: dict  # {dies: casos}
    median: float | None = None  # el temps habitual; None si hi ha pocs casos
    slow: int | None = None  # el 10 % que més triga: aquests dies o més


def ended_within(field, starts_on, ends_on) -> Q:
    return Q(**{f"{field}__date__gte": starts_on, f"{field}__date__lte": ends_on})


def stage_days(moments) -> list[int | None]:
    """Els dies de cada etapa d'un cas; `None`, la que s'ha saltat."""
    last, found = timezone.localdate(moments[0]), []
    for moment in moments[1:]:
        if moment is None:
            found.append(None)
            continue
        day = max(timezone.localdate(moment), last)
        found.append((day - last).days)
        last = day
    return found


def timing(days, min_cases) -> Timing:
    days = sorted(days)
    counts = dict(Counter(days))
    if len(days) < min_cases:
        return Timing(len(days), counts)
    return Timing(len(days), counts, median(days), days[ceil(len(days) * 0.9) - 1])


def summary(cases: Cases, min_cases) -> tuple[Timing, list[Timing], int | None]:
    """(El tràmit sencer, cada etapa, el número de l'etapa que el frena). La que frena és la que
    habitualment triga més; amb una sola etapa, o amb pocs casos, cap."""
    by_case = [stage_days(moments) for moments in cases.finished]
    total = timing([sum(day or 0 for day in days) for days in by_case], min_cases)
    stages = [
        timing([day for day in days if day is not None], min_cases)
        for days in zip(*by_case, strict=True)
    ]
    known = [(stage.median, -n) for n, stage in enumerate(stages) if stage.median]
    slowest = -max(known)[1] if len(stages) > 1 and total.median is not None and known else None
    return total, stages, slowest


def charge_cases(starts_on, ends_on) -> Cases:
    """Càrrec creat → pagat (el darrer pagament que compta, confirmat al servidor)."""
    S = Charge.Status
    paid = Charge.objects.filter(status=S.PAID).annotate(
        paid_at=Max("payments__paid_at", filter=Q(payments__cancellation__isnull=True))
    )
    return Cases(
        list(
            paid.filter(ended_within("paid_at", starts_on, ends_on)).values_list(
                "created_at", "paid_at"
            )
        ),
        Charge.objects.filter(status__in=(S.PENDING, S.RETURNED)).count(),
    )
