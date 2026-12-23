"""«Sol·licituds de baixa» (ENC-076; P-1136 C; RN-M02-67; AC31): les baixes d'activitats que els
socis demanen fora de termini, amb la decisió i el motiu. Qui té AC31 de consulta les veu; amb «Sí»,
les respon. El servei (`leave_requests`) ho torna a comprovar. Dels participants, només el nom i si
la inscripció és pagada: cap import ni dada de contacte."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.permissions import permission_required

from .. import leave_requests, permissions
from ..member_cancellation import paid
from ..models import LeaveRequest
from . import see_other

PAGE = "administration:leave_requests"
PAGE_SIZE = 25


@never_cache
@permission_required(permissions.LEAVE_REQUESTS)
@require_http_methods(["GET", "POST"])
def leave_requests_view(request):
    failed = {}
    if request.method == "POST":
        pk, decision = request.POST.get("sollicitud", ""), request.POST.get("decisio")
        if not pk.isdigit() or decision not in ("accepta", "rebutja"):
            raise Http404
        leave = get_object_or_404(LeaveRequest.objects.select_related("enrolment"), pk=pk)
        accept, reason = decision == "accepta", request.POST.get("motiu", "")
        try:
            leave_requests.decide(
                leave, accept=accept, reason=reason, by=request.user, request=request
            )
        except ValidationError as exc:
            failed = {"pk": leave.pk, "error": " ".join(exc.messages), "reason": reason}
        else:
            messages.success(
                request,
                _("Baixa acceptada: la inscripció queda cancel·lada.")
                if accept
                else _("Baixa no acceptada: la inscripció continua."),
            )
            return see_other(PAGE)
    pending = [
        {
            "leave": leave,
            "paid": paid(leave.enrolment),
            "own": leave.enrolment.person_id == request.user.person_id,
            "failed": failed if failed.get("pk") == leave.pk else None,
        }
        for leave in leave_requests.pending(by=request.user)
    ]
    if failed and not any(row["failed"] for row in pending):  # algú altre ja l'ha tancada
        messages.error(request, failed["error"])
    closed = Paginator(leave_requests.closed(by=request.user), PAGE_SIZE)
    context = {
        "pending": pending,
        "page": closed.get_page(request.GET.get("pagina")),
        "can_decide": permissions.can(request.user, permissions.LEAVE_REQUESTS),
        "max_reason": leave_requests.MAX_REASON,
    }
    return render(request, "activities/leave_requests.html", context)
