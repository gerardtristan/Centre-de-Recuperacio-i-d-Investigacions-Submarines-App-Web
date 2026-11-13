"""Cancel·lacions i propostes de devolució (T-M02-15; P-M02-D passos 3 i 4; RN-M02-12 i
RN-M02-13; CA-M02-14 i CA-M02-15; AC4, AC17 i AC18).

- **El participant cancel·la la seva inscripció** (AC4): només abans de la data límit
  d'inscripció (RN-M02-12). No se li demana cap motiu escrit: queda «Cancel·lada pel
  participant», perquè un text lliure seria una porta d'entrada de dades de salut.
- **El club cancel·la una inscripció** (AC17), amb motiu, mentre l'activitat no s'ha fet.
- **El club cancel·la l'activitat** (`states.cancel`, AC7): totes les inscripcions vives passen a
  `cancelled` amb el motiu de l'activitat (P-M02-D pas 4), i tothom rep l'avís, també la llista
  d'espera.
- **Diners.** Un càrrec pendent s'anul·la amb motiu. Si el càrrec ja és pagat, es crea una
  **proposta de devolució** de l'import pagat (el 100 %, RN-M02-13; la política de cancel·lació
  del participant és una pregunta oberta, S-M02-05, i mentrestant el tresorer decideix,
  RN-M02-12). **Cap devolució no es fa sense el tresorer** (CA-M02-14): el 02 només proposa.
- **La plaça que queda lliure** s'ofereix al primer de la llista d'espera, si les inscripcions
  són obertes.

**Propostes de devolució.** El tresorer (AC18) les veu a la seva llista i les pot **rebutjar amb
motiu**. Fer la devolució és del 05b (`payments.refund`, T-M05b-13), que encara no existeix:
fins llavors una proposta no es pot marcar com a feta des de la plataforma.

**Concrecions d'implementació** (dins de les regles; al diari de la T-M02-15)

- «Abans de la data límit» es mira per l'hora: si el responsable ha tancat les inscripcions abans
  d'hora, el participant encara pot cancel·lar fins a la data límit.
- El permís per cancel·lar la inscripció d'una altra persona és AC17 («proposar una devolució per
  cancel·lació»): és qui pot originar la proposta.
- Qui té una plaça oferta i cancel·la queda `cancelled` (no `expired`): ha dit que no hi va.

**Fora d'aquesta peça:** els esdeveniments `enrolment.cancelled` i `activity.cancelled` de la 049
(T-M02-35, que espera el mecanisme de la T-M05b-21), cancel·lar amb un pagament en curs
(T-M02-36, 05b) i fer la devolució (05b).
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.accounts.models import Account
from apps.core import audit, charges
from apps.core.models import Charge

from . import enrolment as enrolments
from . import notifications, permissions, waitlist
from .models import Activity, Enrolment, RefundProposal

S = Enrolment.Status
A = Activity.Status
P = RefundProposal.Status
ORIGIN = "activities.cancellation"
PROPOSED = "activities.refund_proposal.created"
REJECTED = "activities.refund_proposal.rejected"
PARTICIPANT_REASON = "Cancel·lada pel participant."
# Estats de l'activitat en què el participant, o el club, encara pot cancel·lar una inscripció.
BEFORE_IT_HAPPENS = (A.OPEN, A.REGISTRATION_CLOSED, A.IN_PROGRESS)


class CancellationClosed(enrolments.EnrolmentError):
    """Ja no es pot cancel·lar (RN-M02-12)."""


def _is_admin(actor) -> bool:
    return isinstance(actor, Account) and actor.kind == Account.Kind.ADMIN


def is_own(actor, person) -> bool:
    """La mateixa persona: el seu compte personal o el seu enllaç de convidat."""
    if isinstance(actor, Account):
        return actor.kind == Account.Kind.PERSONAL and actor.person_id == person.pk
    return (
        isinstance(actor, audit.Actor)
        and actor.kind == audit.AuditEntry.ActorKind.GUEST
        and actor.person is not None
        and actor.person.pk == person.pk
    )


def can_cancel_own(enrolment, now=None) -> bool:
    """El participant encara la pot cancel·lar ell mateix (per ensenyar o no el botó)."""
    now = now or timezone.now()
    activity = enrolment.activity
    return (
        enrolment.status in Enrolment.LIVE
        and activity.status in (A.OPEN, A.REGISTRATION_CLOSED)
        and now < activity.registration_closes_at
    )


def _release(row, *, actor, reason, request=None) -> RefundProposal | None:
    """Passa a `cancelled` una inscripció viva ja bloquejada i resol el seu càrrec: l'anul·la si
    era pendent, o proposa la devolució si era pagat."""
    if row.status not in Enrolment.LIVE:
        raise ValidationError(_("Aquesta inscripció ja no és viva."))
    enrolments.change_status(row, S.CANCELLED, actor=actor, reason=reason, request=request)
    row.cancelled_reason = reason
    row.cancelled_by = actor if isinstance(actor, Account) else None
    row.waitlist_position = None
    row.payment_due_at = None
    row.offer_expires_at = None
    row.save()
    proposal = None
    charge = row.charge
    if charge is not None and charge.status == Charge.Status.PENDING:
        charges.cancel(charge, reason, by=actor)
    elif charge is not None and charge.status == Charge.Status.PAID:
        proposal = RefundProposal.objects.create(
            enrolment=row,
            charge=charge,
            amount_cents=charge.amount_cents,
            reason=reason,
            # Buit = el sistema: la proposta surt sola de la cancel·lació del participant.
            proposed_by=actor if _is_admin(actor) else None,
            status=P.PROPOSED,
        )
        audit.record(
            PROPOSED,
            actor=actor,
            target=proposal,
            details={
                "enrolment": row.pk,
                "charge": charge.pk,
                "amount_cents": proposal.amount_cents,
            },
            request=request,
        )
    return proposal


@transaction.atomic
def cancel_enrolment(enrolment, *, actor, reason="", now=None, request=None):
    """Cancel·la una inscripció (M02-8). Torna la proposta de devolució, si estava pagada, o
    `None`. `CancellationClosed` si el participant arriba tard."""
    own = is_own(actor, enrolment.person)
    if not own:
        permissions.require(actor, permissions.REFUND_PROPOSE)
    now = now or timezone.now()
    activity = enrolments.lock(enrolment.activity)
    row = (
        Enrolment.objects.select_for_update(of=("self",))
        .select_related("charge", "person")
        .get(pk=enrolment.pk)
    )
    if row.status not in Enrolment.LIVE:
        raise ValidationError(_("Aquesta inscripció ja no és viva."))
    if own:
        if activity.status not in (A.OPEN, A.REGISTRATION_CLOSED) or (
            now >= activity.registration_closes_at
        ):
            raise CancellationClosed(
                _(
                    "La data límit ja ha passat i la inscripció no es pot cancel·lar des d'aquí. "
                    "Parla amb el club."
                )
            )
        reason = PARTICIPANT_REASON
    else:
        reason = (reason or "").strip()
        if not reason:
            raise ValidationError(_("Per cancel·lar una inscripció cal un motiu."))
        if activity.status not in BEFORE_IT_HAPPENS:
            raise ValidationError(
                _("Una inscripció d'una activitat «%(status)s» no es pot cancel·lar.")
                % {"status": activity.get_status_display()}
            )
    was_waiting = row.status == S.WAITLISTED
    proposal = _release(row, actor=actor, reason=reason, request=request)
    row.activity = activity
    notifications.enrolment_cancelled(row, by_club=not own, refund=proposal is not None)
    if was_waiting:
        waitlist.renumber(activity)
    else:
        waitlist.offer_free_places(activity, actor=audit.system(ORIGIN), now=now)
    return proposal


def on_activity_cancelled(activity, *, actor, reason, request=None) -> dict:
    """El que passa amb les inscripcions quan el club cancel·la l'activitat (P-M02-D pas 4). El
    crida `states.cancel`, dins la seva transacció i amb l'activitat bloquejada."""
    done = {"cancelled": 0, "charges_cancelled": 0, "refund_proposals": 0}
    text = _("Activitat cancel·lada pel club: %(reason)s") % {"reason": reason}
    rows = (
        Enrolment.objects.select_for_update(of=("self",))
        .select_related("charge", "person")
        .filter(activity=activity, status__in=Enrolment.LIVE)
        .order_by("id")
    )
    for row in rows:
        pending = row.charge is not None and row.charge.status == Charge.Status.PENDING
        proposal = _release(row, actor=actor, reason=text, request=request)
        row.activity = activity
        notifications.activity_cancelled(row, reason=reason, refund=proposal is not None)
        done["cancelled"] += 1
        done["charges_cancelled"] += int(pending)
        done["refund_proposals"] += int(proposal is not None)
    return done


ERASURE_REASON = "Esborrat RGPD de la persona."


def cancel_for_erasure(person, *, now=None, request=None) -> int:
    """Per a l'esborrat RGPD (L-M02-07): cancel·la les inscripcions vives de la persona en
    activitats que encara no s'han fet, perquè la plaça no quedi ocupada per ningú. Les
    d'activitats ja fetes es conserven: els recomptes no canvien. El crida `privacy.anonymise`,
    dins la transacció de la 00; no demana permís (qui aprova l'esborrat ja l'ha passat)."""
    now = now or timezone.now()
    system = audit.system("activities.erasure")
    done = 0
    pending = Enrolment.objects.filter(
        person=person, status__in=Enrolment.LIVE, activity__status__in=BEFORE_IT_HAPPENS
    )
    for candidate in pending.select_related("activity"):
        activity = enrolments.lock(candidate.activity)
        row = (
            Enrolment.objects.select_for_update(of=("self",))
            .select_related("charge", "person")
            .get(pk=candidate.pk)
        )
        if row.status not in Enrolment.LIVE:
            continue
        was_waiting = row.status == S.WAITLISTED
        _release(row, actor=system, reason=ERASURE_REASON, request=request)
        if was_waiting:
            waitlist.renumber(activity)
        else:
            waitlist.offer_free_places(activity, actor=system, now=now)
        done += 1
    return done


# --- Propostes de devolució (AC17 i AC18) --------------------------------------------------------


def can_see_proposals(by) -> bool:
    """Les propostes es veuen amb AC17 (qui les origina; a la configuració inicial, també el
    tresorer). Resoldre-les demana AC18."""
    return permissions.can(by, permissions.REFUND_PROPOSE, write=False)


def proposals():
    """Totes les propostes, de la més nova a la més antiga. Qui les mostri ha de comprovar abans
    el permís (`can_see_proposals`)."""
    return RefundProposal.objects.select_related(
        "enrolment__activity", "enrolment__person", "charge", "decided_by"
    ).order_by("-created_at", "-id")


def open_proposals(activity):
    return RefundProposal.objects.filter(enrolment__activity=activity, status=P.PROPOSED)


@transaction.atomic
def reject_proposal(proposal, *, by, reason, request=None) -> RefundProposal:
    """El tresorer decideix no fer la devolució, amb motiu (AC18)."""
    permissions.require(by, permissions.REFUND_EXECUTE)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Per rebutjar una proposta de devolució cal un motiu."))
    locked = RefundProposal.objects.select_for_update(of=("self",)).get(pk=proposal.pk)
    if locked.status != P.PROPOSED:
        raise ValidationError(_("Aquesta proposta ja està resolta."))
    audit.record(
        REJECTED,
        actor=by,
        target=locked,
        field="status",
        old=locked.status,
        new=P.REJECTED,
        reason=reason,
        request=request,
    )
    locked.status = P.REJECTED
    locked.decided_by = by
    locked.decided_at = timezone.now()
    locked.decision_reason = reason
    locked.save(update_fields=["status", "decided_by", "decided_at", "decision_reason"])
    return locked
