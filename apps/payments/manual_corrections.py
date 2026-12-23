"""Corregir un pagament registrat a mà per error (ENC-017; P-333, opció A del tauler, oberta).

Com la 045 per a una transferència: el càrrec torna a «pendent», el pagament queda anul·lat amb el
motiu (`charges.revert_manual_payment`, M14), l'ingrés té el seu contramoviment
(`treasury.reverse`) i l'intent i el rebut queden anul·lats (`transfers.on_cancellation_saved`),
tot o res. Res no s'edita ni s'esborra. El soci i el carnet, la inscripció i la llicència no
canvien sols (P-110, com la 045; P-1087 A, decisió 131): en rep l'avís qui edita les quotes, qui
inscriu a mà o qui tramita les llicències.

Darrere de l'interruptor `SWITCH`, apagat (D2: diners). Apagat, el servei i la ruta responen «no
trobat» i l'acció no surt. No s'encén a producció sense la resposta del tresorer a la P-333."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils.translation import gettext as _

from apps.activities import notifications as activities
from apps.core import business_settings, charges
from apps.core.models import Charge, Payment
from apps.licences import events as licences
from apps.members import fees as member_fees
from apps.treasury import services as treasury
from apps.treasury.models import Movement

from .models import RefundRequest

SWITCH = "payments.manual_payment_correction_enabled"  # P-333 (D2): apagat
# L'avís a qui edita les quotes (`members.fees.notify_fee_editors`), amb el seu text al correu.
NOTICE_MANUAL_REVERTED = "manual_payment_reverted"


def enabled() -> bool:
    return bool(business_settings.get(SWITCH))


@transaction.atomic
def revert(payment: Payment, *, reason: str, by) -> Charge:
    """Anul·la el pagament a mà `payment` amb motiu i torna el càrrec. Tornar-ho a enviar es
    rebutja (el pagament ja està anul·lat). Un pagament amb una devolució no es corregeix així."""
    if not enabled():
        raise Http404
    charge = charges.revert_manual_payment(payment, reason, by=by)  # M14, motiu, bloqueig
    refunds = RefundRequest.objects.filter(payment=payment)
    if refunds.exclude(status=RefundRequest.Status.DISCARDED).exists():
        raise ValidationError(_("Aquest pagament té una devolució: no es corregeix així."))
    income = Movement.objects.get(payment=payment, kind=Movement.Kind.INCOME)
    treasury.reverse(income, reason=reason, by=by, origin=treasury.MANUAL_PAYMENT_CORRECTION)
    fee = getattr(charge, "annual_fee", None)
    if fee is not None:
        member_fees.notify_fee_editors(fee, NOTICE_MANUAL_REVERTED)
    else:
        activities.notify_payment_reverted(charge)
        licences.notify_payment_reverted(charge)
    return charge
