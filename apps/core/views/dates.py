"""El calendari del camp de data (ENC-170, decisió 134; `apps/core/dates.py`). Sense permís propi,
com la safata d'avisos: els festius no són cap dada personal i el que hi ha programat el dona cada
mòdul només si el compte ho pot veure. El que no pot veure no hi surt de cap manera, tampoc com a
«un altre». Només lectura."""

import calendar
import datetime

from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.html import escape
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .. import club_calendar, dates


def _month_away(day, months):
    """El mateix dia d'un altre mes, o l'últim si no en té tants (31 de març → 28 de febrer)."""
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return datetime.date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


@never_cache
@require_GET
def calendar_month_view(request):
    """El mes de `data` (avui, si no se'n dona cap). Amb `tria`, que hi posa el guió, cada dia és un
    botó; sense JavaScript, una pàgina per consultar-lo."""
    today = timezone.localdate()
    active = dates.parse(request.GET.get("data"))
    if active is None or not 1900 < active.year < 2200:  # any sense sentit: el mes d'avui
        active = today
    first = active.replace(day=1)
    last = _month_away(first, 1) - datetime.timedelta(days=1)
    marked = club_calendar.between(first, last)
    programme = dates.programme(request.user, first, last)

    def cell(day):
        if day.month != active.month:
            return None
        club_day, titles = marked.get(day), programme.get(day, [])
        said = [dates.in_words(day), club_day and club_day.reason, ", ".join(titles)]
        return {
            "day": day,
            "label": ". ".join(filter(None, said)),
            "club_day": club_day,
            "titles": titles,
            "weekend": day.weekday() > 4,
            "active": day == active,
            "today": day == today,
        }

    month = calendar.Calendar().monthdatescalendar(first.year, first.month)
    weeks = [[cell(day) for day in week] for week in month]
    context = {
        "first": first,
        "weeks": weeks,
        "listed": [c for week in weeks for c in week if c and (c["club_day"] or c["titles"])],
        "previous": _month_away(active, -1),
        "next": _month_away(active, 1),
        "weekdays": [first + datetime.timedelta(days=n - first.weekday()) for n in range(7)],
        "pick": "tria" in request.GET,
    }
    return render(request, "core/calendari_mes.html", context)


@never_cache
@require_GET
def calendar_day_view(request):
    """El text de sota del camp, en canviar-lo: la data en paraules, si és al calendari del club i,
    en un termini, quants dies són abans de l'inici."""
    value = request.GET.get("data", "")
    day = dates.parse(value)
    if day is None:
        return HttpResponse("")
    said = [dates.note(day, dates.parse(request.GET.get("inici")))]
    if club_day := club_calendar.on(day):
        said.append(f"{club_day.reason}.")
    if value.endswith("T00:00"):  # el calendari tria el dia, però no l'hora
        said.append(_("Comprova l'hora: ara són les 00:00."))
    return HttpResponse(escape(" ".join(said)))
