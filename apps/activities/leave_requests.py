"""Sol·licituds de baixa d'una activitat (ENC-076; P-1136 C, decisió 131; RN-M02-67; AC31).

El soci la demana quan ja no pot cancel·lar sol (`member_cancellation.request_leave`). Qui té AC31
la respon, sempre **amb motiu**, i el soci rep la resposta:

- **Acceptar** cancel·la la inscripció pel camí de sempre (`cancellation.cancel_live`): s'anul·la el
  càrrec pendent i s'avança la llista d'espera. **Cap diner no torna sol:** si és pagada, es crea la
  proposta de devolució que ja hi havia (RN-M02-13), que decideix el tresorer (AC18).
- **No acceptar** no canvia res de la inscripció. El soci en pot tornar a demanar una.

Ningú no respon la seva. AC31 no dona cap altre permís sobre les inscripcions: la secretaria el
té i continua sense AC5 (S-M02-16). Si la inscripció deixa de ser viva per un altre camí, la
sol·licitud ja no s'ha de respondre i surt entre les tancades. Els motius només són a la sol·licitud
i a les seves entrades del registre, on arriba l'esborrat RGPD.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit

from . import cancellation, notifications, permissions, states
from . import enrolment as enrolments
from .models import Enrolment, LeaveRequest

S = LeaveRequest.Status
DECIDED = "activities.leave_request.decided"
MAX_REASON = 500


def _open():
    return LeaveRequest.objects.filter(status=S.PENDING, enrolment__status__in=Enrolment.LIVE)


def _rows(rows):
    return rows.select_related(
        "enrolment__person__member",  # ENC-122: l'etiqueta `persona`, sense consulta per fila
        "enrolment__activity",
        "enrolment__charge",
        "decided_by__person",
    )


def pending(*, by):
    """Les que s'han de respondre, la més antiga primer."""
    permissions.require(by, permissions.LEAVE_REQUESTS, write=False)
    rows = _rows(_open()).prefetch_related("enrolment__reinforcement_requests__charge")
    return rows.order_by("created_at", "pk")


def closed(*, by):
    """Les respostes i les que ja no cal respondre, la més nova primer."""
    permissions.require(by, permissions.LEAVE_REQUESTS, write=False)
    return _rows(LeaveRequest.objects.exclude(pk__in=_open())).order_by("-created_at", "-pk")


def pending_count(account) -> int:
    """Cua de feina de l'Inici. Sense AC31, 0."""
    if not permissions.can(account, permissions.LEAVE_REQUESTS, write=False):
        return 0
    return _open().count()


def _still_editable(activity, row, now) -> None:
    if not states.is_editable(activity):
        raise ValidationError(
            _("L'activitat ja està tancada: la inscripció no es pot cancel·lar des d'aquí.")
        )


def decide(leave, *, accept: bool, reason, by, now=None, request=None) -> LeaveRequest:
    """Respon la sol·licitud. Si s'accepta i era pagada, la proposta de devolució queda feta."""
    permissions.require(by, permissions.LEAVE_REQUESTS)
    if by.person_id == leave.enrolment.person_id:
        raise ValidationError(_("És la teva sol·licitud: l'ha de respondre una altra persona."))
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Escriu el motiu de la resposta."))
    if len(reason) > MAX_REASON:
        raise ValidationError(
            _("El motiu no pot passar de %(max)s caràcters.") % {"max": MAX_REASON}
        )
    now = now or timezone.now()
    with transaction.atomic():
        enrolments.lock(leave.enrolment.activity)  # abans de mirar si encara és viva (ENC-092)
        locked = _rows(LeaveRequest.objects.select_for_update(of=("self",))).get(pk=leave.pk)
        if locked.status != S.PENDING or locked.enrolment.status not in Enrolment.LIVE:
            raise ValidationError(_("Aquesta sol·licitud ja està tancada."))
        if accept:
            cancellation.cancel_live(
                locked.enrolment,
                by=by,
                check=_still_editable,
                now=now,
                request=request,
                tell=False,
                reason=_("El club ha acceptat la baixa que va demanar."),
            )
        locked.status = S.ACCEPTED if accept else S.REFUSED
        locked.decided_by, locked.decided_at, locked.decision_reason = by, now, reason
        locked.save()
        audit.record(
            DECIDED, actor=by, target=locked, field="status", old=S.PENDING, new=locked.status,
            reason=reason, details={"enrolment": locked.enrolment_id}, request=request,
        )  # fmt: skip
        notifications.notify_leave_answer(locked)
    return locked
