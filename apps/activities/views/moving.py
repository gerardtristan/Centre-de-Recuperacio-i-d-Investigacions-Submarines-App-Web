"""«Canvia de data» (ENC-165 (c); `moving.py`), a la finestra comuna des del mes, arrossegant o amb
el botó, o com a pàgina sense JavaScript. AC7 amb edició; sense, «no trobat». «Mira què passarà» és
un GET que no deixa res desat; ho desa el POST, amb l'empremta del que s'ha vist."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core import dates
from apps.core.permissions import permission_required, request_permissions

from .. import month, moving
from ..models import Activity
from ..permissions import MANAGE
from .calendar import a_day


def _told(effects) -> str:
    """Què es mou i a qui s'avisa."""
    text = []
    if effects.sessions:
        n = effects.sessions
        text.append(
            ngettext(
                "Es mou %(n)s sessió, amb la mateixa hora.",
                "Es mouen %(n)s sessions, amb la mateixa hora.",
                n,
            )
            % {"n": n}
        )
    if effects.begun:
        text.append(_("Les que ja s'han fet es queden com són."))
    if effects.people:
        n = effects.people
        text.append(
            ngettext("S'avisarà %(n)s persona inscrita.", "S'avisarà %(n)s persones inscrites.", n)
            % {"n": n}
        )
    else:
        text.append(_("No hi ha ningú inscrit: no s'avisa ningú."))
    if effects.sessions:
        text.append(_("Els instructors no reben cap avís."))
    return " ".join(text)


def _month_url(day) -> str:
    return f"{reverse('administration:activity_calendar_month')}?data={day:%Y-%m-%d}"


@permission_required(MANAGE, write=True)
@never_cache
@require_http_methods(["GET", "POST"])
def move_view(request, pk):
    activity = get_object_or_404(Activity.objects.prefetch_related("sessions"), pk=pk)
    now_on = month.day_of(activity)
    if not month.movable(activity):
        messages.error(request, _("«%(title)s» ja no es pot moure.") % {"title": activity.title})
        return redirect(_month_url(now_on))
    sent = request.POST if request.method == "POST" else request.GET
    day, error, effects = a_day(sent.get("data")), "", None
    who = {"by": request.user, "granted": request_permissions(request)}
    if request.method == "POST":
        try:
            if day is None:
                raise ValidationError(_("Escriu la nova data."))
            done = moving.move(
                activity, day, seen=sent.get("versio"), reason=sent.get("motiu"),
                request=request, **who,
            )  # fmt: skip
        except ValidationError as problem:
            error = " ".join(problem.messages)
        else:
            told = {"title": activity.title, "date": f"{day:%d/%m/%Y}"}
            messages.success(request, _("Fet: «%(title)s» passa al %(date)s.") % told)
            for text in [*done.material, *dates.warnings(done.days)]:
                messages.warning(request, text)
            return redirect(_month_url(day))
    if day:
        try:
            effects = moving.preview(activity, day, **who)
        except ValidationError as problem:
            error = error or " ".join(problem.messages)
    url = reverse("administration:activity_move", args=[activity.pk])
    shown = {
        "titol": activity.title,
        "data": day or now_on,
        "mirar_url": url,
        "accio_url": url,
        "error": error,
    }
    if effects:
        shown |= {
            "mirat": True,
            "avisats": _told(effects),
            "xocs": effects.clashes,
            "material": effects.material,
            "cal_motiu": bool(effects.people),
            "versio": effects.stamp,
        }
    context = {"moure": shown, "month_url": _month_url(now_on)}
    return render(request, "activities/activity_move.html", context)
