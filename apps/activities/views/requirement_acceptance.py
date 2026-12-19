"""Acceptar els requisits que falten a un participant (R18-08; P-1104; RN-M02-65; AC30). S'hi
arriba des de la fila del participant: una pantalla amb el que faltava i el motiu obligatori
(mai dades de salut). El permís i el que es pot acceptar els torna a comprovar el servei."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .. import permissions, requirement_acceptance
from ..models import Activity, Enrolment
from . import see_other

PAGE = "administration:activity_participants"
REASON_HELP = gettext_lazy(
    "Queda a la inscripció i al registre d'activitat. No hi escriguis dades de salut."
)


@never_cache
@require_http_methods(["GET", "POST"])
def accept_view(request, pk, enrolment_pk):
    activity = get_object_or_404(Activity, pk=pk)
    permissions.require(request.user, permissions.REQUIREMENTS_ACCEPT, activity, request=request)
    enrolment = get_object_or_404(
        Enrolment.objects.select_related("person"), pk=enrolment_pk, activity=activity
    )
    error = None
    if request.method == "POST":
        try:
            requirement_acceptance.accept(
                enrolment, by=request.user, reason=request.POST.get("motiu", ""), request=request
            )
        except ValidationError as exc:
            error = " ".join(exc.messages)
        else:
            messages.success(request, _("Requisits acceptats."))
            return see_other(PAGE, activity.pk)
    elif not requirement_acceptance.needs_acceptance(enrolment):
        messages.error(request, _("Aquesta inscripció no té requisits per acceptar."))
        return see_other(PAGE, activity.pk)
    context = {
        "activity": activity,
        "enrolment": enrolment,
        "missing": enrolment.requirements_warning.splitlines(),
        "error": error,
        "reason_help": REASON_HELP,
        "min_reason": requirement_acceptance.MIN_REASON,
        "max_reason": requirement_acceptance.MAX_REASON,
        "data": request.POST,
    }
    return render(request, "activities/requirements_accept.html", context)
