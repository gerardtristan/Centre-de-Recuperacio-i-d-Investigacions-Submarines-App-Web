"""«Reenvia un enllaç de pagament» (B7; ENC-032): els càrrecs pendents amb un enllaç de convidat o
una alternativa de pagament ja enviats, i el botó de «Quotes» de la fitxa del soci (P-310 A,
decisió 131), que hi torna sense passar per cap pantalla de pagaments. B7 amb edició al servidor;
sense, «no trobat». El nom del pagador, només amb P4 (P-247); l'adreça no surt ni es pot canviar."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.charges import euros
from apps.core.models import Charge
from apps.core.permissions import has_perm, permission_required

from . import resend
from .payment_admin_views import NAMES


@never_cache
@permission_required(resend.RESEND, write=True)
@require_http_methods(["GET", "POST"])
def resend_view(request):
    if request.method == "POST":
        pk = request.POST.get("carrec", "")
        charge = get_object_or_404(Charge, pk=int(pk) if pk.isdecimal() else 0)
        try:
            if resend.resend(charge, by=request.user, request=request):
                messages.success(request, _("Enllaç reenviat al correu de contacte."))
            else:
                messages.success(request, _("Ja s'ha reenviat fa un moment: no cal repetir-ho."))
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        fee = getattr(charge, "annual_fee", None)
        if "fitxa" in request.POST and fee is not None:
            url = reverse("administration:member_detail", args=[fee.member_id])
            response = redirect(f"{url}?obre=quotes")  # ENC-123: la secció, oberta
        else:
            response = redirect("administration:payments_resend")
        response.status_code = 303  # tornar enrere no torna a enviar el formulari
        return response
    names = has_perm(request.user, NAMES)
    rows = [
        {
            "charge": charge,
            "amount": euros(charge.amount_cents),
            "payer": charge.person if names else None,
            "guest": charge.resend_kind == resend.GUEST_LINK,
        }
        for charge in resend.resendable()
    ]
    return render(request, "payments/resend.html", {"rows": rows, "names": names})
