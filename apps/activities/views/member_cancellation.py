"""El soci es dona de baixa d'una activitat des de «Les meves activitats» (R18-10; P-1106;
RN-M02-67; AC4). Àrea personal: la inscripció és sempre una de la persona del compte (si no,
«no trobat») i mai una de convidat. La pantalla diu què passarà segons el que el servei decideix
(`member_cancellation.route`): cancel·lar, o enviar una sol·licitud de baixa al club."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.charges import euros

from .. import member_cancellation
from ..models import Enrolment
from . import see_other

PAGE = "activities:mine"
REASON_HELP = gettext_lazy("Queda al registre d'activitat. No hi escriguis dades de salut.")


@never_cache
@require_http_methods(["GET", "POST"])
def cancel_view(request, pk):
    row = get_object_or_404(
        Enrolment.objects.select_related("activity", "charge"),
        pk=pk, person=getattr(request.user, "person", None),
    )  # fmt: skip
    if row.channel == Enrolment.Channel.GUEST:
        raise Http404
    route = member_cancellation.route(row)
    if route is None:
        messages.error(request, _("Aquesta inscripció ja no està activa."))
        return see_other(PAGE)
    error = None
    if request.method == "POST":
        reason = request.POST.get("motiu", "")
        seen = request.POST.get("pagat")
        try:
            # ENC-169: si el que hi ha pagat ha canviat des que s'ha ensenyat, no es fa res.
            if seen is not None and seen != str(member_cancellation.paid_cents(row)):
                raise ValidationError(
                    _("L'import pagat ha canviat mentre ho miraves. Torna-ho a llegir i confirma.")
                )
            if route == member_cancellation.CANCEL:
                member_cancellation.cancel(row, by=request.user, reason=reason, request=request)
                messages.success(request, _("Inscripció cancel·lada."))
            else:
                member_cancellation.request_leave(
                    row, by=request.user, reason=reason, request=request
                )
                messages.success(request, _("Sol·licitud enviada: el club te'n respondrà."))
            return see_other(PAGE)
        except ValidationError as exc:
            error = " ".join(exc.messages)
    paid = member_cancellation.paid_cents(row)
    context = {
        "enrolment": row,
        "activity": row.activity,
        "route": route,
        "to_cancel": member_cancellation.CANCEL,
        "paid": paid,
        "amount": euros(paid) if paid else "",
        "error": error,
        "reason_help": REASON_HELP,
        "max_reason": member_cancellation.MAX_REASON,
        "data": request.POST,
    }
    return render(request, "activities/member_cancel.html", context)
