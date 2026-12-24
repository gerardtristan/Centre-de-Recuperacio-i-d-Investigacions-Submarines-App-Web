"""Què fa el 02 quan es paga un dels seus càrrecs (T-M02-10; M02-8; CA-M02-07; 049).

`on_charge_paid(event)` és el subscriptor de l'esdeveniment `charge.paid` (es registra a
`ActivitiesConfig.ready`). El 05b no crida mai el 02: emet l'esdeveniment i el 02 s'hi subscriu.

- Només mira els càrrecs amb origen `activities`.
- **Idempotent:** la cua no repeteix un lliurament fet (`EventDelivery`) i, si l'esdeveniment
  arriba dues vegades, una inscripció ja confirmada no canvia ni torna a avisar.
- **No es fia de l'esdeveniment:** torna a llegir el càrrec i només confirma si és «pagat».
- Una inscripció que ja no espera el pagament (caducada o cancel·lada, L-M02-01) **no es
  confirma**: en queda una sola entrada al registre perquè es revisi, i la proposta de devolució
  (T-M02-36, RN-M02-37; P-1258). També la del reforç, si ja no es devia.
- Una inscripció encara viva d'una activitat **cancel·lada** tampoc no es confirma: es cancel·la
  amb el motiu del club i en queda la proposta de devolució (RN-M02-13; ENC-092).

**Fora d'aquesta peça:** la confirmació per correu amb el calendari (T-M02-21) i la imputació de
l'ingrés a l'activitat (04).
"""

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.core import audit
from apps.core.models import AuditEntry, Charge

from . import extensions
from .models import Activity, Enrolment, RefundProposal, ReinforcementRequest

S = Enrolment.Status
CHARGE_ORIGIN = "activities"
ACTOR = audit.system("activities.charge_paid")
CONFIRMED = "activities.enrolment.confirmed"
PAID_NOT_CONFIRMED = "activities.enrolment.paid_not_confirmed"


def lock_charge(enrolment) -> Charge | None:
    """El càrrec de la inscripció, amb l'estat d'ara i bloquejat fins al final de la transacció:
    si el pagament acaba d'entrar, no s'anul·la com si encara fos pendent (ENC-092)."""
    if enrolment.charge_id:
        enrolment.charge = Charge.objects.select_for_update().get(pk=enrolment.charge_id)
    return enrolment.charge


def lock_charges(enrolments) -> list[Charge]:
    """Els càrrecs d'aquestes inscripcions i dels seus reforços (RN-M02-15; ENC-097), com
    `lock_charge` i sempre en el mateix ordre: qui casa una transferència també en bloqueja uns
    quants, i no s'han d'esperar l'un a l'altre."""
    reinforcement = ReinforcementRequest.objects.filter(enrolment__in=enrolments)
    ids = {row.charge_id for row in enrolments} | set(
        reinforcement.values_list("charge_id", flat=True)
    )
    return list(Charge.objects.select_for_update().filter(pk__in=ids - {None}).order_by("pk"))


def owed_reinforcement(enrolment, since) -> set[int]:
    """P-1253 (A; decisió 132): els càrrecs dels reforços que el participant ja havia començat quan
    es va cancel·lar la inscripció (`since`), que es continuen devent, proposta per proposta. Cap,
    si l'activitat és cancel·lada. Una classe d'abans, que no diu de quina proposta és (ENC-110),
    compta per a totes."""
    if enrolment.activity.status == Activity.Status.CANCELLED:
        return set()
    given = enrolment.reinforcement_sessions.filter(cancelled=False, starts_at__lte=since)
    started = enrolment.reinforcement_requests.filter(charge__isnull=False)
    if not given.filter(reinforcement_request=None).exists():
        started = started.filter(sessions__in=given)
    return set(started.values_list("charge_id", flat=True))


def unpayable(charge_ids) -> set[int]:
    """P-1258 (A): els càrrecs d'una inscripció acabada i els dels seus reforços que ja no es deuen
    (`charges.register_unpayable_check`). Un reforç sense proposta ni anul·lació en espera és el que
    es va deixar pendent perquè es continua devent (`cancellation.settle_charges`)."""
    ended = Enrolment.objects.filter(status__in=Enrolment.ENDED)
    found = set(ended.filter(charge__in=charge_ids).values_list("charge_id", flat=True))
    extra = ReinforcementRequest.objects.filter(charge__in=charge_ids, enrolment__in=ended)
    extra = {row.charge_id: row.enrolment for row in extra.select_related("enrolment__activity")}
    proposals = RefundProposal.objects.filter(charge__in=extra)
    proposed = dict(proposals.values_list("charge_id", "created_at")) if extra else {}
    for charge_id, enrolment in extra.items():
        since = enrolment.void_pending_since or proposed.get(charge_id)
        if since is not None and charge_id not in owed_reinforcement(enrolment, since):
            found.add(charge_id)
    return found


@transaction.atomic
def on_charge_paid(event) -> Enrolment | None:
    """Passa a `confirmed` la inscripció del càrrec pagat. Torna la inscripció confirmada, o `None`
    si no hi ha res a fer."""
    payload = event.payload
    if payload.get("origin") != CHARGE_ORIGIN:
        return None
    paid = Charge.objects.filter(pk=payload.get("charge"), origin=CHARGE_ORIGIN).first()
    if paid is None:
        return None
    # Primer l'activitat i després la inscripció, com qui cancel·la (ENC-092).
    row = Enrolment.objects.filter(Q(charge=paid) | Q(reinforcement_requests__charge=paid)).first()
    if row is None:
        return None
    activity = Activity.objects.select_for_update(of=("self",)).get(pk=row.activity_id)
    enrolment = Enrolment.objects.select_for_update(of=("self",)).select_related("charge")
    enrolment = enrolment.get(pk=row.pk)
    paid.refresh_from_db()
    if paid.status != Charge.Status.PAID:
        return None
    if enrolment.status == S.CONFIRMED:
        return None
    if enrolment.status == S.CANCELLED and enrolment.void_pending_since is not None:
        # RN-M02-37: cancel·lada mentre es pagava; no es confirma, es proposa la devolució.
        from .cancellation import settle_charges

        settle_charges(enrolment, by=ACTOR, since=enrolment.void_pending_since)
        return None
    if paid.pk != enrolment.charge_id:  # el d'un reforç: no confirma ni cancel·la res
        # P-1258: si ja en tenia una proposta, `propose_refund` mira si s'ha de tornar a obrir.
        if unpayable([paid.pk]) or RefundProposal.objects.filter(charge=paid).exists():
            from .cancellation import propose_refund

            propose_refund(enrolment, paid)
        return None
    if enrolment.status == S.PENDING_PAYMENT and activity.status == Activity.Status.CANCELLED:
        from .cancellation import cancel_by_club

        cancel_by_club(enrolment, by=ACTOR, reason=activity.cancellation_reason, now=timezone.now())
        return None
    if enrolment.status != S.PENDING_PAYMENT:
        seen = AuditEntry.objects.filter(
            action=PAID_NOT_CONFIRMED, target_id=str(enrolment.pk)
        ).exists()
        if not seen:
            audit.record(
                PAID_NOT_CONFIRMED,
                actor=ACTOR,
                target=enrolment,
                details={"status": enrolment.status, "charge": enrolment.charge_id},
            )
        if enrolment.status in Enrolment.ENDED:  # P-1258: el tresorer l'ha casat amb la bona
            from .cancellation import propose_refund

            propose_refund(enrolment, paid)
        return None
    enrolment.status, enrolment.payment_due_at = S.CONFIRMED, None
    enrolment.save(update_fields=["status", "payment_due_at", "updated_at"])
    audit.record(
        CONFIRMED,
        actor=ACTOR,
        target=enrolment,
        field="status",
        old=S.PENDING_PAYMENT,
        new=S.CONFIRMED,
        details={"charge": enrolment.charge_id, "event": event.pk},
    )
    extensions.enrolment_confirmed.send(sender=Enrolment, enrolment=enrolment)
    return enrolment
