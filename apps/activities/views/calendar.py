"""El calendari de l'administració, per setmana, per dia i quatre setmanes (ENC-165;
`calendar.py` i `month.py`). Només lectura: amb AC7, tot; amb AC9 i sense AC7, les sessions on el
compte fa classe; si no, «no trobat»."""

import datetime

from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.core import club_calendar, dates
from apps.core.models import ClubDay
from apps.core.permissions import has_perm, request_permissions

from .. import calendar, extensions, month, reassign
from ..permissions import MANAGE

DAY, WEEK = datetime.timedelta(days=1), datetime.timedelta(days=7)


def a_day(value) -> datetime.date | None:
    """El dia que diu `value`, si l'any té sentit."""
    day = dates.parse(value)
    return day if day and 1900 < day.year < 2200 else None


def _asked(request) -> datetime.date:
    """El dia de `data`; avui, si no se'n dona cap de bo."""
    return a_day(request.GET.get("data")) or timezone.localdate()


def _calendar(request, start, end):
    found = calendar.Calendar(request.user, start, end, permissions=request_permissions(request))
    if not found.allowed:
        raise Http404
    return found


def _url(name, day) -> str:
    return f"{reverse(f'administration:{name}')}?data={day:%Y-%m-%d}"


def _edits(request) -> bool:
    return has_perm(request.user, MANAGE, write=True, permissions=request_permissions(request))


def _reassign_url(session) -> str:
    """«Canvia qui la dona», si encara es pot canviar."""
    if session is None or not reassign.can_change(session):
        return ""
    return reverse("administration:session_reassign", args=[session.pk])


@never_cache
@require_GET
def week_view(request):
    asked, today = _asked(request), timezone.localdate()
    monday = asked - asked.weekday() * DAY
    days = [monday + n * DAY for n in range(7)]
    found = _calendar(request, monday, days[-1])
    marked = club_calendar.between(monday, days[-1])
    bounds = {"start": f"{monday:%d/%m}", "end": f"{days[-1]:%d/%m/%Y}"}
    week = {
        "titol": _("Setmana del %(start)s al %(end)s") % bounds,
        "abans_url": _url("activity_calendar", monday - WEEK),
        "avui_url": reverse("administration:activity_calendar"),
        "despres_url": _url("activity_calendar", monday + WEEK),
        "dies": [
            {
                "data": day,
                "url": _url("activity_calendar_day", day),
                "avui": day == today,
                # Sense el nom, que a la columna estreta se surt del dia: es llegeix en obrir-lo.
                "tancat": marked[day].get_kind_display() if day in marked else "",
                "sessions": [calendar.shown(found, e) for e in found.entries if e.day == day],
            }
            for day in days
        ],
    }
    context = {"setmana": week, "xocs": found.clashes, "found": found}
    context["mes_url"] = _url("activity_calendar_month", monday)
    return render(request, "activities/calendar.html", context)


@never_cache
@require_GET
def month_view(request):
    """Quatre setmanes, cada activitat un sol cop (`month.py`)."""
    asked, today = _asked(request), timezone.localdate()
    monday = asked - asked.weekday() * DAY
    days = [monday + n * DAY for n in range(28)]
    found = _calendar(request, monday, days[-1])
    marked, activities = (
        club_calendar.between(monday, days[-1]),
        month.by_day(found, move=_edits(request)),
    )
    shown = [
        {
            "data": day,
            "avui": day == today,
            "tancat": marked[day].get_kind_display() if day in marked else "",
            "activitats": activities.get(day, []),
        }
        for day in days
    ]
    bounds = {"start": f"{monday:%d/%m}", "end": f"{days[-1]:%d/%m/%Y}"}
    weeks = {
        "titol": _("Del %(start)s al %(end)s") % bounds,
        "abans_url": _url("activity_calendar_month", monday - 4 * WEEK),
        "avui_url": reverse("administration:activity_calendar_month"),
        "despres_url": _url("activity_calendar_month", monday + 4 * WEEK),
        "total": sum(len(rows) for rows in activities.values()),
        "setmanes": [shown[n : n + 7] for n in range(0, 28, 7)],
    }
    context = {"mes": weeks, "found": found, "setmana_url": _url("activity_calendar", monday)}
    return render(request, "activities/calendar.html", context)


@never_cache
@require_GET
def day_view(request):
    day = _asked(request)
    found = _calendar(request, day, day)
    counts = calendar.confirmed(found.entries)
    material, club_day = extensions.calendar_material(), club_calendar.on(day)
    closed = club_day is not None and club_day.kind == ClubDay.Kind.CLOSED
    changes = _edits(request)
    shown = {
        "data": day,
        "abans_url": _url("activity_calendar_day", day - DAY),
        "setmana_url": _url("activity_calendar", day),
        "despres_url": _url("activity_calendar_day", day + DAY),
        "tancat": club_day.name if closed else "",
        "sessions": [
            calendar.shown(found, e)
            | calendar.enrolled(found, e, counts)
            | {"reassigna_url": _reassign_url(e.session) if changes else ""}
            for e in found.entries
        ],
        "material": material
        and material.day(request.user, day, permissions=request_permissions(request)),
    }
    # Un festiu no vol dir que el club tanqui: es diu a part.
    holiday = club_day.reason if club_day and not closed else ""
    context = {"dia": shown, "holiday": holiday, "found": found}
    return render(request, "activities/calendar.html", context)
