"""Passar llista i incidències a l'administració (T-M02-16; P-M02-E; AC9; C3; CA-M02-16 i
CA-M02-17). Pensat per al mòbil.

- **Permís i abast.** AC9. Amb l'abast «les seves sessions» només s'obren les sessions on es fa
  classe; fora, «no trobat» i registre. L'abast es comprova abans que el mètode i abans que res
  no es desi (ho fa el servei).
- **Què es veu.** El que torna `attendance.roll`: dels confirmats, nom, titulacions i llicència
  sí o no. Cap correu, telèfon, document ni pagament; l'instructor tampoc veu qui no ha pagat.
- **Marcar** és un POST petit per persona. Amb HTMX la fila es torna a pintar sola; sense
  JavaScript, la pàgina es recarrega. El servei és idempotent: si el mòbil reenvia una marca
  quan torna la cobertura (`static/js/passar-llista.js`), no es duplica res (CA-M02-17).
- **Incidències:** només operatives. El camp diu «sense dades de salut» (RN-M02-17).
"""

import datetime

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseBadRequest, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.core.permissions import permission_required

from .. import attendance, permissions
from ..forms import IncidentForm
from ..models import Activity, Enrolment, Session
from ..permissions import ASSESSMENT, ATTENDANCE, MANAGE, PARTICIPANTS, can
from . import see_other

RECENT_DAYS = 30


def _activity(pk):
    return get_object_or_404(Activity, pk=pk)


def _session(activity, raw):
    """La sessió de l'adreça, només si és d'aquesta activitat."""
    if raw in (None, ""):
        return None
    if not str(raw).isdigit():
        raise Http404
    return get_object_or_404(Session, pk=int(raw), activity=activity)


def _roll_url(activity, session):
    url = reverse("administration:activity_roll", args=[activity.pk])
    return f"{url}?sessio={session.pk}" if session is not None else url


@never_cache
@permission_required(ATTENDANCE)
@require_GET
def my_sessions_view(request):
    """Les sessions on fa classe qui mira: l'entrada de l'instructor per passar llista."""
    since = timezone.localdate() - datetime.timedelta(days=RECENT_DAYS)
    today = timezone.localdate()
    rows = [
        {
            "session": session,
            "activity": session.activity,
            "today": timezone.localdate(session.starts_at) == today,
        }
        for session in attendance.my_sessions(request.user, since=since)
    ]
    return render(request, "activities/my_sessions.html", {"rows": rows})


@never_cache
@permission_required(ATTENDANCE)
@require_http_methods(["GET", "POST"])
def roll_view(request, pk):
    """La llista d'una sessió (curs) o del dia (sortida), amb les incidències. El POST hi afegeix
    una incidència."""
    activity = _activity(pk)
    raw = request.POST.get("sessio") if request.method == "POST" else request.GET.get("sessio")
    session = _session(activity, raw)
    if activity.kind == Activity.Kind.COURSE and session is None:
        return _course_sessions(request, activity)
    try:
        roll = attendance.roll(activity, session, viewer=request.user, request=request)
    except ValidationError as error:
        messages.error(request, error.messages[0])
        return see_other("administration:activity_roll", activity.pk)
    form = IncidentForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            attendance.add_incident(
                activity,
                by=request.user,
                kind=form.cleaned_data["kind"],
                description=form.cleaned_data["description"],
                session=session,
                request=request,
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Incidència registrada."))
            response = see_other("administration:activity_roll", activity.pk)
            response["Location"] = _roll_url(activity, session)
            return response
    context = {
        "activity": activity,
        "session": session,
        "roll": roll,
        "form": form,
        "incidents": attendance.incidents(activity, session, viewer=request.user),
        "can_write": can(request.user, ATTENDANCE, session if session else activity),
        "back_to_sheet": can(request.user, MANAGE, write=False),
        "participants_link": can(request.user, PARTICIPANTS, activity, write=False),
        "assessment_link": activity.kind == Activity.Kind.COURSE
        and can(request.user, ASSESSMENT, activity, write=False),
        "day": attendance.day_of(activity, session),
    }
    return render(request, "activities/roll.html", context)


def _course_sessions(request, activity):
    """Un curs es passa per sessió: primer es tria quina. Qui no en pot passar cap, «no trobat»."""
    sessions = list(attendance.sessions_to_roll(activity, viewer=request.user))
    if not sessions and not can(request.user, ATTENDANCE, activity, write=False):
        # Deixa l'intent al registre si té el permís però l'activitat no és seva (CA-M02-16).
        permissions.require(request.user, ATTENDANCE, activity, write=False, request=request)
    if request.method != "GET":
        raise Http404
    context = {
        "activity": activity,
        "sessions": sessions,
        "back_to_sheet": can(request.user, MANAGE, write=False),
    }
    return render(request, "activities/roll_sessions.html", context)


@never_cache
@permission_required(ATTENDANCE, write=True)
def mark_view(request, pk):
    """Marca una persona present o absent. Amb HTMX torna la fila; sense, torna a la llista."""
    activity = _activity(pk)
    session = _session(activity, request.POST.get("sessio"))
    # L'abast, abans que el mètode i abans de buscar la inscripció: fora de les seves sessions,
    # «no trobat» i registre (CA-M02-16).
    permissions.require(
        request.user, ATTENDANCE, session if session is not None else activity, request=request
    )
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    raw = request.POST.get("inscripcio", "")
    if not raw.isdigit():
        return HttpResponseBadRequest(_("Falta la inscripció."))
    enrolment = get_object_or_404(
        Enrolment.objects.select_related("activity", "person"), pk=int(raw), activity=activity
    )
    present = {"1": True, "0": False}.get(request.POST.get("present"))
    error = ""
    try:
        attendance.mark(enrolment, session, present=present, by=request.user, request=request)
    except ValidationError as failure:
        error = failure.messages[0]
    if not request.headers.get("HX-Request"):
        if error:
            messages.error(request, error)
        response = see_other("administration:activity_roll", activity.pk)
        response["Location"] = _roll_url(activity, session)
        return response
    roll = attendance.roll(activity, session, viewer=request.user, request=request)
    row = next((item for item in roll.rows if item.enrolment_id == enrolment.pk), None)
    if row is None:
        raise Http404
    context = {
        "activity": activity,
        "session": session,
        "row": row,
        "roll": roll,
        "can_write": True,
        "error": error,
    }
    return render(request, "activities/_roll_row.html", context)
