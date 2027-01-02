"""Cancel·lacions i propostes de devolució (T-M02-15; P-M02-D passos 3 i 4; RN-M02-12 i RN-M02-13;
CA-M02-14 i CA-M02-15; S-M02-23).

- **El participant cancel·la** (`cancel_enrolment`): el seu compte personal, o qui inscriu
  presencialment (AC5) en nom seu, només abans de la data límit d'inscripció (RN-M02-12). Si
  estava pendent de pagament, el càrrec s'anul·la; si estava pagada, es crea una proposta de
  devolució de l'import pagat (mentre la junta no fixi la política, S-M02-05) per al tresorer. La
  plaça que s'allibera s'ofereix al primer de la llista (T-M02-13).
- **El club cancel·la l'activitat** (`cancel_activity`, AC7; també per meteorologia): l'activitat
  passa a `cancelled` (`states.cancel`), totes les inscripcions vives a `cancelled`, els càrrecs
  pendents s'anul·len i els pagats tenen una proposta del 100 % (RN-M02-13). La comissió del
  proveïdor no es recupera (RN-T11): ho porta la 04.
- **Les classes de reforç** (RN-M02-15; ENC-097) tenen càrrec propi i segueixen la inscripció: el
  pendent s'anul·la i del pagat es proposa la devolució, una proposta per càrrec. Si és el
  participant qui es dona de baixa, el reforç pendent de pagar que ja ha començat es continua
  devent (P-1253 A, decisió 132) i, si després el paga, no es proposa tornar-l'hi (MAN-69).
- **El tresorer decideix** (`decide_refund`, AC18): fa la devolució amb el 05b (`payments.refund`,
  que també demana B5 i és idempotent per la clau de la proposta) o la rebutja amb motiu. Cap
  devolució no es fa sense el tresorer (CA-M02-14).

**Amb un pagament en curs** (T-M02-36; RN-M02-37; CA-M02-39): el càrrec no es pot anul·lar
mentre l'intent del 05b no acaba (RN-M05b-22). La inscripció es cancel·la igualment i s'omple
`void_pending_since`. `retry_pending_voids` (tasca de la cua) anul·la el càrrec quan l'intent
acaba sense pagar; si acaba pagat, `charges.on_charge_paid` no confirma res i crea la proposta de
devolució de l'import pagat.

**Alhora** (ENC-092): qui s'inscriu, paga o cancel·la bloqueja primer l'activitat, després les
inscripcions i al final els càrrecs (`charges.lock_charges`). Així, en cancel·lar l'activitat, ja no
hi pot entrar ningú, i un pagament que arriba pel mig deixa la proposta i no un càrrec anul·lat.

**Esdeveniments** (T-M02-35; RN-M02-36; CA-M02-38): cada inscripció cancel·lada emet
`enrolment.cancelled` i l'activitat cancel·lada, `activity.cancelled`, dins la mateixa transacció
(`apps.core.events`: lliurats a la cua i un sol cop per subscriptor). Només identificadors, cap
dada personal. Avui no s'hi subscriu cap mòdul: el 03 allibera el material amb el `post_save` de la
inscripció i de l'activitat (`equipment.closing`).

**Avisos** (T-M02-21b): a cada inscrit, amb `notifications.notify_cancelled`.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.accounts.models import Account
from apps.core import audit, charges, events
from apps.core.models import Charge
from apps.payments import refunds
from apps.payments.models import PaymentAttempt

from . import batches, deadlines, notifications, permissions, states
from . import enrolment as enrolments
from .charges import lock_charges, owed_reinforcement
from .models import Enrolment, RefundProposal

S = Enrolment.Status
REFUND_DECIDED = "activities.refund_decided"


def _reason(reason) -> str:
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Cal escriure el motiu de la cancel·lació."))
    return reason


def _cancel_row(row, *, by, reason, now, request=None) -> list[RefundProposal]:
    """Cancel·la una inscripció viva ja bloquejada, amb els seus càrrecs (`settle_charges`). Torna
    les propostes de devolució, si n'hi ha."""
    lock_charges([row])
    if row.status == S.OFFERED:  # RN-M02-03: una plaça oferta no acceptada caduca
        enrolments.change_status(row, S.EXPIRED, actor=by, reason=reason, request=request)
    else:
        enrolments.change_status(row, S.CANCELLED, actor=by, reason=reason, request=request)
        row.cancelled_reason = reason
        row.cancelled_by = by if isinstance(by, Account) else None
    row.waitlist_position = row.payment_due_at = row.offer_expires_at = None
    row.save()
    return settle_charges(row, by=by, reason=reason, since=now)


def settle_charges(row, *, by, since, reason="") -> list[RefundProposal]:
    """El càrrec d'una inscripció cancel·lada i els dels seus reforços: el pendent s'anul·la, del
    pagat es proposa la devolució (RN-M02-12 i 13) i el que s'està pagant s'espera, amb
    `void_pending_since` (RN-M02-37). `since`: quan es va cancel·lar."""
    proposals, waiting = [], False
    owed = owed_reinforcement(row, since)
    later = row.void_pending_since is not None  # ja era cancel·lada: s'espera un pagament
    for charge in lock_charges([row]):
        # Amb proposta, se n'ha desfet el pagament: ho decideix el tresorer (RN-T19, P-1258).
        proposed = RefundProposal.objects.filter(charge=charge).exists()
        if charge.status == Charge.Status.PAID:
            if later and charge.pk in owed and not proposed and not _was_paying(charge, since):
                continue  # MAN-69: ha pagat el que encara devia
            proposals.append(propose_refund(row, charge))
        elif charge.status != Charge.Status.PENDING:
            continue
        elif deadlines.paying(charge):  # abans que `owed`: si el pagament entra, cal la proposta
            waiting = True
        elif charge.pk not in owed and not proposed:
            charges.cancel(charge, reason or row.cancelled_reason, by=by)
    pending = since if waiting else None
    if row.void_pending_since != pending:
        row.void_pending_since = pending
        row.save(update_fields=["void_pending_since", "updated_at"])
    return proposals


def _was_paying(charge, since) -> bool:
    """Si l'intent que ha pagat el càrrec ja era en curs en cancel·lar (RN-M02-37), com `paying`:
    una transferència anunciada no hi compta."""
    paid = charge.attempts.filter(status=PaymentAttempt.Status.PAID, created_at__lte=since)
    return paid.exclude(method=PaymentAttempt.Method.TRANSFER).exists()


def _emit_enrolment(row, *, by: str) -> None:
    """RN-M02-36: `by` és qui cancel·la, «participant» o «club» (per a la regla de devolució)."""
    events.emit(
        events.ENROLMENT_CANCELLED,
        {"enrolment": row.pk, "activity": row.activity_id, "previous_status": row.status, "by": by},
    )


def propose_refund(row, charge, reason="") -> RefundProposal:
    """La proposta de l'import pagat (RN-M02-12 i RN-M02-13: ara totes dues són el pagat, S-M02-05),
    menys el que ja s'ha tornat. Una sola per càrrec: si ja n'hi ha, només es torna a obrir la
    descartada d'un pagament anterior (P-1258). El 03 hi passa el lloguer pagat d'una assignació
    cancel·lada (P-531 B), amb el seu motiu."""
    proposal, created = RefundProposal.objects.get_or_create(
        charge=charge,
        defaults={
            "enrolment": row,
            "amount_cents": refunds.refundable(charge),
            "reason": reason or row.cancelled_reason or row.get_status_display(),
        },
    )
    if not created and refunds.propose_again(proposal, charge):
        proposal.refresh_from_db()
    return proposal


SYSTEM = audit.system("activities.pending_voids")


def retry_pending_voids() -> int:
    """RN-M02-37: anul·la el càrrec de les inscripcions cancel·lades amb un pagament en curs quan
    l'intent ja ha acabat sense pagar. Si s'ha pagat, en deixa la proposta. Torna quantes resol.
    Una que falla no atura les altres (MAN-92)."""
    pending = Enrolment.objects.filter(void_pending_since__isnull=False)

    def settle(pk) -> bool:
        row = Enrolment.objects.select_for_update(of=("self",)).get(pk=pk)
        if row.void_pending_since is None:
            return False
        settle_charges(row, by=SYSTEM, since=row.void_pending_since)
        return row.void_pending_since is None

    keys = list(pending.values_list("pk", flat=True))
    return sum(batches.one_by_one(keys, settle, "Càrrec pendent d'anul·lar de la inscripció"))


def _check_canceller(enrolment, by) -> None:
    if isinstance(by, Account) and by.kind == Account.Kind.PERSONAL:
        if by.person_id != enrolment.person_id:
            raise Http404
        return
    permissions.require(by, permissions.ENROL_IN_PERSON, enrolment.activity)


def _registration_open(activity, row, now) -> None:
    """RN-M02-12: la cancel·lació de qui és al taulell o del participant, abans de la data límit."""
    if activity.registration_closes_at <= now:
        raise ValidationError(
            _("La data límit d'inscripció ja ha passat: parla amb el responsable.")
        )


def cancel_enrolment(enrolment, *, by, reason, now=None, request=None) -> RefundProposal | None:
    """El participant (o AC5 en nom seu) cancel·la abans de la data límit (RN-M02-12)."""
    return cancel_as_participant(
        enrolment, by=by, reason=reason, now=now, request=request, check=_registration_open
    )


def cancel_as_participant(
    enrolment, *, by, reason, check, now=None, request=None
) -> RefundProposal | None:
    """Cancel·la com a participant. Les regles de cada via són a `cancel_enrolment` (RN-M02-12) i a
    `member_cancellation.cancel` (RN-M02-67)."""
    _check_canceller(enrolment, by)
    return cancel_live(enrolment, by=by, reason=reason, check=check, now=now, request=request)


def cancel_live(
    enrolment, *, by, reason, check, now=None, request=None, tell=True
) -> RefundProposal | None:
    """La cancel·lació d'una inscripció viva, **sense comprovar cap permís**: ho ha fet qui la
    crida. `check(activity, row, now)` diu si ara es pot (ValidationError si no) i la resta és igual
    per a qui cancel·la: càrrecs, propostes de devolució, llista d'espera i avís (`tell`;
    l'acceptació d'una baixa ja envia la seva resposta, `leave_requests.decide`). Torna la primera
    proposta: la de la inscripció, si era pagada."""
    reason, now = _reason(reason), now or timezone.now()
    with transaction.atomic():
        activity = enrolments.lock(enrolment.activity)
        row = Enrolment.objects.select_for_update(of=("self",)).select_related("charge")
        row = row.get(pk=enrolment.pk)
        if row.status not in Enrolment.LIVE:
            raise ValidationError(_("Aquesta inscripció ja no està activa."))
        check(activity, row, now)
        _emit_enrolment(row, by="participant")
        proposals = _cancel_row(row, by=by, reason=reason, now=now, request=request)
        if tell:
            notifications.notify_cancelled(row, by_club=False)  # T-M02-21b
        deadlines.renumber(activity)
        deadlines.offer_free_places(activity, now=now)
    return proposals[0] if proposals else None


def cancel_by_club(row, *, by, reason, now, request=None) -> list[RefundProposal]:
    """RN-M02-13: una inscripció ja bloquejada d'una activitat que el club ha cancel·lat, amb
    l'esdeveniment i l'avís."""
    _emit_enrolment(row, by="club")
    proposals = _cancel_row(row, by=by, reason=reason, now=now, request=request)
    notifications.notify_cancelled(row, by_club=True, reason=reason)  # T-M02-21b: amb el motiu
    return proposals


def cancel_activity(activity, *, by, reason, now=None, request=None) -> list[RefundProposal]:
    """El club cancel·la l'activitat: propostes del 100 % per als pagats (RN-M02-13)."""
    permissions.require(by, permissions.MANAGE)
    reason, now = _reason(reason), now or timezone.now()
    with transaction.atomic():
        # Bloqueja l'activitat abans de llegir les inscripcions: qui s'hi inscrivia ja hi és.
        states.cancel(activity, by=by, reason=reason, now=now, request=request)
        events.emit(events.ACTIVITY_CANCELLED, {"activity": activity.pk})
        rows = Enrolment.objects.select_for_update(of=("self",))
        rows = list(rows.filter(activity=activity, status__in=Enrolment.LIVE))
        lock_charges(rows)  # tots d'una vegada, i per ordre
        return [
            proposal
            for row in rows
            for proposal in cancel_by_club(row, by=by, reason=reason, now=now, request=request)
        ]


def decide_refund(proposal, *, approve: bool, note: str, by) -> RefundProposal:
    """AC18: el tresorer fa la devolució amb el 05b o la rebutja amb motiu. Si el 05b falla, la
    proposta continua «proposada» i es pot tornar a provar."""
    permissions.require(by, permissions.REFUND_EXECUTE)
    refunds.reject_own(proposal.charge, by=by)
    note = (note or "").strip()
    if not note:
        raise ValidationError(_("Cal un motiu que expliqui la decisió."))
    if proposal.status != RefundProposal.Status.PROPOSED:
        raise ValidationError(_("Aquesta proposta de devolució ja està decidida."))
    request = None
    if approve:
        request = refunds.refund_proposal(proposal, proposal.charge, reason=note, by=by)
    with transaction.atomic():
        locked = RefundProposal.objects.select_for_update().get(pk=proposal.pk)
        if locked.status != RefundProposal.Status.PROPOSED:
            return locked
        locked.status = RefundProposal.Status.DONE if approve else RefundProposal.Status.REJECTED
        locked.refund, locked.decision_reason = request, note
        locked.decided_by, locked.decided_at = by, timezone.now()
        locked.save()
        audit.record(
            REFUND_DECIDED, actor=by, target=locked, field="status",
            old=RefundProposal.Status.PROPOSED, new=locked.status, reason=note,
            details={"amount_cents": locked.amount_cents, "charge": locked.charge_id},
        )  # fmt: skip
    return locked
