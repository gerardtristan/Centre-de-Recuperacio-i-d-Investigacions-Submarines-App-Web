"""El soci es dona de baixa d'una activitat (R18-10; P-1106; RN-M02-67; VC-73; AC4).

El titular de la inscripció (el seu compte personal; mai un convidat ni un altre compte) fa una de
dues coses, segons `route`:

- **Cancel·lar** (`cancel`), si l'activitat encara no ha començat i **no hi ha cap pagament fet**,
  o **fins a `activities.member_cancel_deadline_days` dies abans de l'inici** (VC-73; 0 = només
  sense pagament). És el servei de cancel·lació de sempre (`cancellation.cancel_as_participant`):
  la inscripció passa a `cancelled`, la plaça s'allibera i la llista d'espera avança (RN-M02-07;
  amb les inscripcions tancades no s'ofereix cap plaça, decisió 103), s'anul·la el càrrec pendent
  i queda al registre d'activitat. **Si hi havia pagament**, només es crea una **proposta de
  devolució** per al tresorer (RN-M02-13, AC17): cap devolució automàtica, cap diner es mou.
- **Demanar la baixa** (`request_leave`), fora de termini o un cop començada l'activitat: una
  sol·licitud amb motiu, que queda al registre d'activitat i s'envia per correu a qui pot cancel·lar
  en nom del participant (AC5). Res de diners.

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
from apps.core.models import AuditEntry, Charge

from . import cancellation, notifications
from .models import Enrolment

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


def paid(enrolment) -> bool:
    charge = enrolment.charge
    return charge is not None and charge.status == Charge.Status.PAID


def requested(enrolment) -> bool:
    """Ja ha enviat la sol·licitud de baixa (una sola per inscripció)."""
    return AuditEntry.objects.filter(
        action=REQUESTED, target_type="activities.enrolment", target_id=str(enrolment.pk)
    ).exists()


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


def cancel(enrolment, *, by, reason="", now=None, request=None):
    """El soci cancel·la la seva inscripció (RN-M02-67). Sense motiu, queda un text neutre. Torna
    la proposta de devolució, si en tenia pagament."""
    _holder(enrolment, by)
    reason = (reason or "").strip()[:MAX_REASON] or _("Cancel·lada pel participant.")
    return cancellation.cancel_as_participant(
        enrolment, by=by, reason=reason, now=now, request=request, check=_check
    )


def request_leave(enrolment, *, by, reason, now=None, request=None) -> None:
    """El soci demana la baixa fora de termini (RN-M02-67): registre i avís per correu."""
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
        kind = route(row, now)
        if kind is None:
            raise ValidationError(_("Aquesta inscripció ja no està activa."))
        if kind == CANCEL:
            raise ValidationError(_("Encara pots cancel·lar la inscripció directament."))
        if requested(row):
            raise ValidationError(_("Ja has enviat una sol·licitud de baixa d'aquesta inscripció."))
        notified = notifications.notify_leave_request(row, reason, paid=paid(row))
        if not notified:
            # Sense cap destinatari amb correu, el soci no ha de veure «enviada»: es desfà tot.
            raise ValidationError(
                _("Ara mateix no hi ha ningú a qui avisar.")
                + " "
                + _("Torna-ho a provar més tard o escriu al club.")
            )
        audit.record(
            REQUESTED, actor=by, target=row, reason=reason,
            details={"activity": row.activity_id, "paid": paid(row), "notified": notified},
            request=request,
        )  # fmt: skip
