"""«Sol·licituds de baixa» (ENC-076; P-1136 C; RN-M02-67; AC31): les baixes d'activitats que els
socis demanen fora de termini, amb la decisió i el motiu. Qui té AC31 de consulta les veu; amb «Sí»,
les respon. El servei (`leave_requests`) ho torna a comprovar. Dels participants, només el nom i si
la inscripció és pagada: cap import ni dada de contacte. Les tancades són a l'altra pestanya,
«Historial» (ENC-145), amb el mateix permís."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Case, Value, When
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.listing import Listing, ListingForm, between, by_label, full_name, matches
from apps.core.models import Person
from apps.core.permissions import permission_required

from .. import leave_requests, permissions
from ..member_cancellation import paid
from ..models import LeaveRequest
from . import see_other

PAGE = "administration:leave_requests"
S = LeaveRequest.Status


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
    context = {
        "pending": pending,
        "pending_count": len(pending),
        "can_decide": permissions.can(request.user, permissions.LEAVE_REQUESTS),
        "max_reason": leave_requests.MAX_REASON,
    }
    return render(request, "activities/leave_requests.html", context)


class LeaveHistoryForm(ListingForm):
    estat = forms.ChoiceField(
        label=gettext_lazy("Estat"),
        required=False,
        choices=[
            ("", gettext_lazy("Totes")),
            (S.ACCEPTED.value, S.ACCEPTED.label),
            (S.REFUSED.value, S.REFUSED.label),
        ],
    )


HISTORY_ORDERS = {
    "persona": ["enrolment__person__last_name", "enrolment__person__first_name"],
    "activitat": ["enrolment__activity__title"],
    "demanada": ["created_at"],
    "estat": [
        by_label(
            "status",
            [
                (S.ACCEPTED, S.ACCEPTED.label),
                (S.REFUSED, S.REFUSED.label),
                (S.PENDING, gettext_lazy("Ja no cal respondre-la")),  # la inscripció ja no hi és
            ],
        )
    ],
}


@never_cache
@permission_required(permissions.LEAVE_REQUESTS)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-120)
def leave_history_view(request, vista):
    """Les tancades, la més nova primer (ENC-145). D'una persona anonimitzada no es busca el nom."""
    form = LeaveHistoryForm(
        request,
        search_label=gettext_lazy("Persona o activitat"),
        date_label=gettext_lazy("Demanada"),
    )
    data = form.filters
    closed = leave_requests.closed(by=request.user).filter(between(data, "created_at__date"))
    if data.get("estat"):
        closed = closed.filter(status=data["estat"])
    if text := data.get("q"):
        active = When(
            enrolment__person__status=Person.Status.ACTIVE, then=full_name("enrolment__person__")
        )
        closed = closed.alias(searched_name=Case(active, default=Value(""))).filter(
            matches(text, "searched_name", "enrolment__activity__title")
        )
    found = Listing(request, form, closed, orders=HISTORY_ORDERS, default="-demanada")
    pending_count = leave_requests.pending_count(request.user)
    return found.render("activities/leave_history.html", {"pending_count": pending_count})
