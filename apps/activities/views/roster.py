"""«Quadrant de la setmana» (ENC-171 (b); `roster.py`). AC7 amb edició; si no, «no trobat». Obrir-lo
i «Proposa» no desen res: ho fa el POST de «Confirma», tot o res, com «Canvia qui la dona»."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.permissions import permission_required

from .. import availability, roster
from ..availability import DAY, WEEK
from ..calendar import person_name
from ..permissions import MANAGE
from .calendar import a_day
from .reassign import _choices, _row, _told


def _url(monday, propose=False) -> str:
    url = f"{reverse('administration:instructor_roster')}?data={monday:%Y-%m-%d}"
    return f"{url}&proposa=1" if propose else url


def _lesson(session, proposed=False) -> dict:
    start, end = timezone.localtime(session.starts_at), timezone.localtime(session.ends_at)
    return {
        "data": start.date(),
        "titol": session.activity.title,
        "classe": session.get_kind_display(),
        "hores": f"{start:%H:%M}–{end:%H:%M}",
        "url": f"{reverse('administration:activity_calendar_day')}?data={start:%Y-%m-%d}",
        "proposada": proposed,
    }


def _line(week, person, done) -> dict:
    """La fila d'un instructor: una casella per dia, amb el que ha dit i les seves sessions."""
    lessons = [_lesson(s) for s in week.lessons[person.pk] if week.in_week(s)]
    lessons += [_lesson(s, True) for s, chosen in done.items() if person in chosen]
    lessons.sort(key=lambda lesson: (lesson["data"], lesson["hores"]))
    days = []
    for day in week.days:
        state, text = availability.says(week.said[person.pk], day)
        shown = [lesson for lesson in lessons if lesson["data"] == day]
        days.append({"data": day, "estat": state, "text": text, "sessions": shown})
    url = reverse("administration:instructor_availability_person", args=[person.pk])
    return {"nom": person_name(person), "url": url, "dies": days}


def _gap(week, session, done) -> dict:
    """Una sessió on en falten: quants, amb la proposta `done`, i, si n'hi ha, per què."""
    left = roster.missing(session) - len(done.get(session, ()))
    level = roster.level_asked(session)
    rules = [roster.explained(rule, names, level) for rule, names in week.why(session, done)]
    text = ngettext("Falta %(n)s instructor", "Falten %(n)s instructors", left) % {"n": left}
    gap = _lesson(session) | {"falten": left, "text": text, "regles": rules}
    if session.instructors.all():
        # Al dia del calendari només hi ha «Canvia qui la dona», que substitueix qui ja hi ha
        detail = reverse("administration:activity_detail", args=[session.activity_id])
        gap |= {"url": f"{detail}?sessio={session.pk}#sessio-{session.pk}", "te_algu": True}
    return gap


def _rows(week, done) -> list[dict]:
    """Una fila per cada instructor que falta i algú pot cobrir."""
    rows = []
    for session in week.short:
        free, proposed = week.can[session.pk], done.get(session, [])
        have, needed = len(session.instructors.all()), session.instructors_needed
        for n in range(min(needed - have, len(free))):
            seat = _("instructor %(n)s de %(total)s") % {"n": have + n + 1, "total": needed}
            chosen = proposed[n] if n < len(proposed) else None
            rows.append(_row(session, free, chosen, None, seat if needed > 1 else ""))
    return rows


@permission_required(MANAGE, write=True)
@never_cache
@require_http_methods(["GET", "POST"])
def roster_view(request):
    asked = a_day(request.GET.get("data")) or timezone.localdate()
    monday = asked - asked.weekday() * DAY
    if request.method == "POST":
        try:
            saved = roster.confirm(_choices(request.POST), monday, by=request.user, request=request)
        except ValidationError as problem:
            messages.error(request, " ".join(problem.messages))
            return HttpResponseRedirect(_url(monday, propose=True), status=303)
        text = ngettext(
            "Fet: s'han posat instructors a %(n)s sessió.",
            "Fet: s'han posat instructors a %(n)s sessions.",
            len(saved),
        )  # fmt: skip
        text = text % {"n": len(saved)} if saved else _("Aquests canvis ja hi són.")
        messages.success(request, text)
        return HttpResponseRedirect(_url(monday), status=303)
    week, proposing = roster.Roster(monday), "proposa" in request.GET
    done = week.propose() if proposing else {}
    bounds = {"start": f"{monday:%d/%m}", "end": f"{week.days[-1]:%d/%m/%Y}"}
    context = {
        "titol": _("Setmana del %(start)s al %(end)s") % bounds,
        "abans_url": _url(monday - WEEK),
        "avui_url": reverse("administration:instructor_roster"),
        "despres_url": _url(monday + WEEK),
        "proposa_url": _url(monday, propose=True),
        "proposant": proposing,
        "dies": week.days,
        "files": [_line(week, person, done) for person in week.people],
    }
    gaps = [_gap(week, session, done) for session in week.short]
    context |= {"sense": gaps, "falten": [g for g in gaps if g["falten"]] if proposing else []}
    if done:
        context["reassigna"] = {
            "accio_url": _url(monday),
            "cancel_url": _url(monday),
            "avisats": _told(week.short, None, enrolled=False),
            "sessions": _rows(week, done),
        }
    return render(request, "activities/roster.html", context)
