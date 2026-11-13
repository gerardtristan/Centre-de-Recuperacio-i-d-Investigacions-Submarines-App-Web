"""Informes operatius i missatge als inscrits, a l'administració (T-M02-21 i T-M02-24; AC15 i
AC20).

- **Informes** (AC20): participants en CSV, horari per imprimir i ocupació. Amb l'abast «les seves
  sessions», només les activitats on es fa classe; fora, «no trobat» i registre (l'abast es
  comprova abans que el mètode). El contingut ve retallat del servidor (`reports`), amb la mateixa
  minimització que la pantalla de participants.
- **Missatge als inscrits** (AC15): un text d'un sol sentit a tothom qui té plaça. El camp diu
  «sense dades de salut».
"""

from django.http import HttpResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.core.permissions import permission_required

from .. import messaging, permissions, reports
from ..forms import MessageForm
from ..models import Activity
from ..permissions import MANAGE, MESSAGE, PARTICIPANTS, REPORTS, can
from . import run, see_other


def _activity(pk):
    return get_object_or_404(Activity, pk=pk)


def _csv(data: bytes, name: str) -> HttpResponse:
    response = HttpResponse(data, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    return response


@never_cache
@permission_required(REPORTS)
def participants_csv_view(request, pk):
    activity = _activity(pk)
    headers, rows = reports.participants_report(activity, viewer=request.user, request=request)
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    return _csv(reports.to_csv(headers, rows), f"participants-{activity.pk}.csv")


@never_cache
@permission_required(REPORTS)
def schedule_view(request, pk):
    activity = _activity(pk)
    data = reports.schedule(activity, viewer=request.user, request=request)
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    context = {
        "activity": activity,
        **data,
        "back": can(request.user, PARTICIPANTS, activity, write=False),
    }
    return render(request, "activities/report_schedule.html", context)


@never_cache
@permission_required(REPORTS)
@require_GET
def occupancy_view(request):
    if request.GET.get("format") == "csv":
        return _csv(reports.occupancy_csv(viewer=request.user), "ocupacio.csv")
    rows = reports.occupancy(viewer=request.user)
    return render(request, "activities/report_occupancy.html", {"rows": rows})


@never_cache
@permission_required(MESSAGE, write=True)
def message_view(request, pk):
    activity = _activity(pk)
    permissions.require(request.user, MESSAGE, activity, request=request)
    if request.method not in ("GET", "POST"):
        return HttpResponseNotAllowed(["GET", "POST"])
    form = MessageForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        done = run(
            request,
            form,
            lambda: messaging.send_message(
                activity, by=request.user, text=form.cleaned_data["text"], request=request
            ),
            lambda count: (
                ngettext(
                    "Missatge enviat a %(count)s persona.",
                    "Missatge enviat a %(count)s persones.",
                    count,
                )
                % {"count": count}
            ),
        )
        if done:
            if can(request.user, PARTICIPANTS, activity, write=False):
                return see_other("administration:activity_participants", activity.pk)
            return see_other("administration:home")
    context = {
        "activity": activity,
        "form": form,
        "recipients": messaging.recipients(activity).count(),
        "back": can(request.user, PARTICIPANTS, activity, write=False),
        "back_to_sheet": can(request.user, MANAGE, write=False),
        "title": _("Missatge als inscrits"),
    }
    return render(request, "activities/activity_message.html", context)
