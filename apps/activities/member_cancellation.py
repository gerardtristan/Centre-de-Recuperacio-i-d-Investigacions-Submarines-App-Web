"""El soci es dona de baixa d'una activitat (R18-10; P-1106; RN-M02-67; VC-73; AC4).

El titular de la inscripció (el seu compte personal; mai un convidat ni un altre compte) fa una de
dues coses, segons `route`:

- **Cancel·lar** (`cancel`), si l'activitat encara no ha començat i **no hi ha cap pagament fet**,
  o **fins a `activities.member_cancel_deadline_days` dies abans de l'inici** (VC-73; 0 = només
  sense pagament). És el servei de cancel·lació de sempre (`cancellation.cancel_as_participant`):
  la inscripció passa a `cancelled`, la plaça s'allibera i la llista d'espera avança (RN-M02-07;
  amb les inscripcions tancades no s'ofereix cap plaça, decisió 103), s'anul·la el càrrec pendent
  i queda al registre d'activitat. **Si hi havia pagament**, només es crea una **proposta de
  devolució** per al tresorer (RN-M02-13): cap devolució automàtica, cap diner es mou.
- **Demanar la baixa** (`request_leave`), fora de termini o un cop començada l'activitat: una
  sol·licitud amb motiu (`LeaveRequest`), que surt a «Sol·licituds de baixa» i s'avisa per correu a
  qui la pot respondre (AC31; `leave_requests.py`). Res de diners.

El motiu és text lliure: l'ajuda del camp diu que no hi vagi cap dada de salut.
"""

import datetime

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.accounts.models import Account
from apps.core import audit, business_settings
from apps.core.models import Charge

from . import cancellation, notifications
from .charges import lock_charges
from .models import Enrolment, LeaveRequest

DEADLINE_KEY = "activities.member_cancel_deadline_days"  # VC-73
REQUESTED = "activities.enrolment.leave_requested"
CANCEL, REQUEST = "cancel", "request"
MAX_REASON = 500


def _holder(enrolment, by) -> None:
    """Només el compte personal del titular, i mai una inscripció de convidat (decisió 021)."""
    if (
        not isinstance(by, Account)
        or by.kind != Account.Kind.PERSONAL
        or by.person_id != enrolment.person_id
        or enrolment.channel == Enrolment.Channel.GUEST
    ):
        raise Http404


def _check_seen(row, seen) -> None:
    """ENC-169 (criteri 2): `seen` és l'import pagat que s'ha ensenyat (el text del formulari). Es
    compara amb els càrrecs ja bloquejats: si entremig ha entrat un pagament, no es fa res."""
    if seen is None:
        return
    now_paid = sum(c.amount_cents for c in lock_charges([row]) if c.status == Charge.Status.PAID)
    if seen != str(now_paid):
        raise ValidationError(
            _("L'import pagat ha canviat mentre ho miraves. Torna-ho a llegir i confirma.")
        )


def paid_cents(enrolment) -> int:
    """El que ha pagat per la inscripció i pels seus reforços (RN-M02-15 i 67; ENC-097)."""
    all_charges = [enrolment.charge, *(r.charge for r in enrolment.reinforcement_requests.all())]
    return sum(c.amount_cents for c in all_charges if c and c.status == Charge.Status.PAID)


def paid(enrolment) -> bool:
    return paid_cents(enrolment) > 0


def route(enrolment, now=None) -> str | None:
    """Què pot fer el soci ara amb aquesta inscripció: `CANCEL`, `REQUEST` o `None` (ja no és
    viva, o l'activitat ja ha acabat). Un cop començada l'activitat, sempre una sol·licitud
    (RN-M02-67)."""
    if enrolment.status not in Enrolment.LIVE:
        return None
    today = timezone.localdate(now or timezone.now())
    if today > enrolment.activity.ends_on:
        return None
    starts = enrolment.activity.starts_on
    if today >= starts:
        return REQUEST
    if not paid(enrolment):
        return CANCEL
    days = business_settings.get(DEADLINE_KEY, today)
    return CANCEL if days > 0 and today <= starts - datetime.timedelta(days=days) else REQUEST


def _check(activity, row, now) -> None:
    if route(row, now) != CANCEL:
        raise ValidationError(
            _("Ja no pots cancel·lar-la directament: envia una sol·licitud de baixa.")
        )


def cancel(enrolment, *, by, reason="", seen=None, now=None, request=None):
    """El soci cancel·la la seva inscripció (RN-M02-67). Sense motiu, queda un text neutre. Torna
    la proposta de devolució, si en tenia pagament."""
    _holder(enrolment, by)
    reason = (reason or "").strip()[:MAX_REASON] or _("Cancel·lada pel participant.")

    def check(activity, row, now):
        _check_seen(row, seen)
        _check(activity, row, now)

    return cancellation.cancel_as_participant(
        enrolment, by=by, reason=reason, now=now, request=request, check=check
    )


def request_leave(enrolment, *, by, reason, seen=None, now=None, request=None) -> None:
    """El soci demana la baixa fora de termini (RN-M02-67). Una de pendent alhora; si el club no
    l'accepta, en pot tornar a demanar una."""
    _holder(enrolment, by)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Cal explicar el motiu de la sol·licitud."))
    if len(reason) > MAX_REASON:
        raise ValidationError(
            _("El motiu no pot passar de %(max)s caràcters.") % {"max": MAX_REASON}
        )
    with transaction.atomic():
        row = (
            Enrolment.objects.select_for_update(of=("self",))
            .select_related("activity", "person", "charge")
            .get(pk=enrolment.pk)
        )
        _check_seen(row, seen)
        kind = route(row, now)
        if kind is None:
            raise ValidationError(_("Aquesta inscripció ja no està activa."))
        if kind == CANCEL:
            raise ValidationError(_("Encara pots cancel·lar la inscripció directament."))
        if row.leave_requests.filter(status=LeaveRequest.Status.PENDING).exists():
            raise ValidationError(_("Ja has enviat una sol·licitud de baixa d'aquesta inscripció."))
        leave = LeaveRequest.objects.create(enrolment=row, reason=reason)
        # L'objecte és la sol·licitud: l'esborrat RGPD hi troba el motiu (`privacy.audit_targets`).
        audit.record(
            REQUESTED, actor=by, target=leave, reason=reason,
            details={"activity": row.activity_id, "enrolment": row.pk, "paid": paid(row),
                     "notified": notifications.notify_leave_request(row, paid=paid(row))},
            request=request,
        )  # fmt: skip
