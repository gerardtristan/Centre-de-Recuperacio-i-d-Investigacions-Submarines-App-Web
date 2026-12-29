"""La fitxa d'un pagament (ENC-131, decisió 134): un intent, què ha passat i quan, els altres
intents del mateix càrrec i les accions que ja hi ha.

- Permís B6 (`payments.view`) al servidor; sense, «no trobat». Només GET: cada botó porta a la
  seva ruta, que torna a comprovar el permís i les guardes.
- Cap nom sense P4 (P-247): ni el pagador, ni qui ha revisat, conciliat o registrat a mà, ni la
  nota d'una revisió, que és text lliure. `payer` i els passos arriben buits a la plantilla;
  `charge` hi arriba sencer, i la plantilla no en llegeix ni la persona ni el concepte, que és a
  `concept`: el del carnet físic porta el número de soci (P-1295).
- Cada pas surt d'una hora desada. L'intent no guarda quan canvia d'estat: ho diu el registre
  d'activitat (`attempts.transition`). Sense hora desada, el pas no surt.
- Els motius escrits per una persona (anul·lar, tornar, registrar a mà) no surten mai. Cap número
  de targeta, IBAN ni cos d'una notificació: el 05b no en té cap."""

from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.activities.models import Activity
from apps.core import charges
from apps.core.charges import euros
from apps.core.models import AuditEntry, Charge
from apps.core.permissions import has_perm, permission_required, request_permissions
from apps.equipment.models import EquipmentAssignment
from apps.members.physical_cards import shown_concept
from apps.treasury.models import Movement, Reconciliation, TransferReference

from . import providers, refunds, resend, transfers
from .models import (
    DirectDebitItem,
    PaymentAttempt,
    ProviderEvent,
    ProviderEventDecision,
    Receipt,
    RefundRequest,
)
from .payment_admin_views import NAMES, VIEW, _notes
from .views import _render_receipt

M, S = PaymentAttempt.Method, PaymentAttempt.Status
# Els estats que no són un pas endavant: la marca d'avís, no la de fet.
STOPPED = {S.FAILED, S.EXPIRED, S.ABANDONED, S.CANCELLED, S.TO_REVIEW}


@never_cache
@permission_required(VIEW)
@require_GET
def payment_view(request, attempt_id):
    attempt = get_object_or_404(
        PaymentAttempt.objects.select_related("charge__person__member", "charge__annual_fee"),
        pk=attempt_id,
    )
    charge = attempt.charge
    perms = request_permissions(request)
    names = has_perm(request.user, NAMES, permissions=perms)
    changes = list(_entries("payments.attempt_status_changed", attempt))
    payment = _payment(attempt, changes)
    item = DirectDebitItem.objects.filter(attempt=attempt).select_related("remittance").first()
    receipt = Receipt.objects.select_related("cancellation").filter(attempt=attempt).first()
    refundable = attempt.status == S.PAID and charge.status == Charge.Status.PAID and payment
    can_refund = refundable and has_perm(
        request.user, refunds.REFUND, write=True, permissions=perms
    )
    others = charge.attempts.exclude(pk=attempt.pk).order_by("-created_at", "-pk")
    # Pagat sense cap intent pagat: una transferència conciliada amb una targeta en curs (P-137).
    elsewhere = None
    if charge.status == Charge.Status.PAID and S.PAID not in {a.status for a in (attempt, *others)}:
        elsewhere = next(iter(charges.active_payments(charge)), None)
    own = charge.person_id == request.user.person_id  # P-1274: ningú no torna un càrrec seu
    context = {
        "attempt": attempt,
        "charge": charge,
        "concept": shown_concept(charge, names),
        "amount": euros(attempt.amount_cents),
        "payer": charge.person if names else None,
        "activity": _activity(charge),
        "fee": getattr(charge, "annual_fee", None),
        "payment": payment,
        "receipt": receipt,
        "reference": _reference(attempt, item),
        "steps": _steps(attempt, changes, payment, item, receipt, names),
        "others": others,
        "elsewhere": elsewhere,
        "can_close": attempt.status == S.TO_REVIEW
        and has_perm(request.user, VIEW, write=True, permissions=perms),
        "can_resend": has_perm(request.user, resend.RESEND, write=True, permissions=perms)
        and resend.can_resend(charge),
        "can_refund": can_refund and not own,
        "own_refund": can_refund and own,
    }
    return render(request, "payments/payment_detail.html", context)


@never_cache
@permission_required(VIEW)
@require_GET
def receipt_view(request, attempt_id):
    """«Veure el rebut» (P-1294 B, decisió 137; RN-M05b-19): el document que té qui paga, amb els
    mateixos permisos que la fitxa. Sense rebut o inexistent, «no trobat». Sense P4, sense la nota
    d'una anul·lació, que és text lliure (P-247)."""
    receipt = get_object_or_404(
        Receipt.objects.select_related("attempt__charge__department"), attempt_id=attempt_id
    )
    names = has_perm(request.user, NAMES)
    concept = shown_concept(receipt.attempt.charge, names)
    back = reverse("administration:payments_detail", args=[attempt_id])
    return _render_receipt(
        request, receipt, back, base="base_admin.html", concept=concept, note=names
    )


def _entries(action, target):
    return AuditEntry.objects.filter(
        action=action, target_type=target._meta.label_lower, target_id=str(target.pk)
    ).order_by("created_at", "pk")


def _payment(attempt, changes):
    """El pagament de l'intent, que no hi té cap clau: el vigent del càrrec si l'intent és «pagat»
    (només n'hi pot haver un) o, si s'ha desfet, el que es va anul·lar just abans."""
    if attempt.status == S.PAID:
        return next(iter(charges.active_payments(attempt.charge)), None)
    undone = next((e.created_at for e in changes if e.new_value == S.CANCELLED), None)
    if undone is None:
        return None
    payments = attempt.charge.payments.filter(
        method=attempt.payment_method, cancellation__cancelled_at__lte=undone
    )
    return payments.order_by("-cancellation__cancelled_at").first()


def _activity(charge):
    """L'activitat del càrrec: d'una inscripció, d'un reforç o del lloguer de material."""
    rented = EquipmentAssignment.objects.filter(charge=charge).values("activity")
    return Activity.objects.filter(
        Q(enrolments__charge=charge)
        | Q(enrolments__reinforcement_requests__charge=charge)
        | Q(pk__in=rented)
    ).first()


def _reference(attempt, item) -> str:
    if attempt.method == M.TRANSFER:  # la del càrrec (RN-T20); aquí no se'n crea cap
        found = TransferReference.objects.filter(charge=attempt.charge)
        return found.values_list("reference", flat=True).first() or ""
    return item.end_to_end_id if item else attempt.provider_order_id


def _step(at, title, detail="", *, stopped=False, by=None, note=""):
    return {
        "at": at,
        "title": title,
        "detail": detail,
        "stopped": stopped,
        "by": by,
        "note": note,
    }


def _steps(attempt, changes, payment, item, receipt, names) -> list[dict]:
    """Què ha passat, per ordre. `names`: amb P4, qui ho ha fet i la nota de la revisió."""
    decision = payment and ProviderEventDecision.objects.filter(payment=payment).first()
    # Una transferència conciliada, un pagament a mà o una notificació lligada: l'intent neix quan
    # ja s'ha cobrat, i el seu «en curs» no és cap pas que hagi passat.
    late = decision or (payment and payment.created_at <= attempt.created_at)
    # P-137: la transferència es va conciliar amb un altre intent en curs, i aquest neix quan acaba.
    waited = (
        late
        and attempt.method == M.TRANSFER
        and _entries(transfers.RECEIPT_PENDING, attempt.charge)
        .filter(created_at__range=(payment.created_at, attempt.created_at))
        .exists()
    )
    recorder = payment.recorded_by if payment and attempt.method == M.MANUAL else None
    steps = [
        _step(
            attempt.created_at,
            _("Creat"),
            _created_by(attempt, decision, late, waited),
            by=names and recorder and recorder.person,
        )
    ]
    for entry in changes:
        if entry.new_value == S.IN_PROGRESS and late:
            continue
        title, detail = _change(attempt, entry, item, receipt)
        if waited and entry.new_value == S.PAID:
            late_hour = _(
                "La transferència ja s'havia conciliat: és l'hora en què ha acabat l'altre intent"
            )
            detail = " · ".join(filter(None, (detail, late_hour)))
        steps.append(_step(entry.created_at, title, detail, stopped=entry.new_value in STOPPED))
    # Un fet nou del proveïdor en canvia el motiu, sense canviar l'estat (`attempts.update_review`).
    steps += [
        _step(e.created_at, _("Motiu de la revisió canviat"), e.new_value, stopped=True)
        for e in _entries("payments.attempt_review_updated", attempt)
    ]
    if item is not None:
        for entry in _entries("payments.remittance.sent", item.remittance):
            steps.append(_step(entry.created_at, _("Enviat al banc")))
    steps += [_notification(event) for event in _events(attempt)]
    steps += _reviews(attempt, names)
    if payment is not None:
        steps += _reconciliations(payment, names)
        done = RefundRequest.objects.filter(payment=payment, status=RefundRequest.Status.DONE)
        steps += [
            _step(row.done_at, _("Diners tornats"), euros(row.amount_cents), stopped=True)
            for row in done
        ]
    return sorted(steps, key=lambda step: step["at"])


def _created_by(attempt, decision, late, waited) -> str:
    # Abans que qui paga: en aquests dos, `started_by` i `guest_link` no diuen qui l'ha obert.
    if attempt.method == M.DIRECT_DEBIT:
        return _("En preparar una remesa")
    if waited:
        return _("Per la plataforma, en acabar l'altre intent")
    if attempt.guest_link_id:
        return _("Per qui paga, amb l'enllaç de pagament")
    if attempt.started_by_id:
        return _("Per qui paga, des del seu compte")
    if attempt.method == M.MANUAL:
        return _("Pagament registrat a mà")
    if decision:
        return _("En lligar una notificació a aquest càrrec")
    if late:
        return _("En conciliar la transferència")
    return _("Per la plataforma")


def _change(attempt, entry, item, receipt) -> tuple[str, str]:
    """El títol i el detall d'un canvi d'estat. El motiu només surt a «a revisar», que és un text
    de la plataforma; els altres els pot haver escrit una persona."""
    status = S(entry.new_value)
    if status == S.IN_PROGRESS:
        if attempt.method == M.TRANSFER:
            return _("Esperant la transferència"), ""
        if attempt.provider_order_id:
            return _("Enviat al proveïdor"), attempt.get_method_display()
    elif status == S.SENT_TO_BANK:  # en fer la remesa, que encara no ha sortit cap al banc
        return _("Posat en una remesa"), item.remittance.period if item else ""
    elif status == S.PAID and receipt:
        return status.label, _("Rebut %(number)s") % {"number": receipt.number}
    elif status == S.TO_REVIEW:
        return status.label, entry.reason
    elif status == S.CANCELLED:
        if attempt.method == M.DIRECT_DEBIT:
            return _("Retornat pel banc"), item.return_reason_code if item else ""
        return status.label, _("El pagament s'ha anul·lat")
    return status.label, ""


def _events(attempt):
    """Les notificacions de l'ordre o de la transacció de l'intent. Una de rebutjada (firma o
    origen no vàlids) no diu res del pagament: no surt."""
    match = Q()
    if attempt.provider_order_id:
        match |= Q(order_id=attempt.provider_order_id)
    if attempt.provider_transaction_id:
        match |= Q(transaction_id=attempt.provider_transaction_id)
    if not match:
        return ProviderEvent.objects.none()
    found = ProviderEvent.objects.filter(match, provider_code=attempt.provider_code)
    return found.exclude(result=ProviderEvent.Result.REJECTED_SIGNATURE).select_related("decision")


def _notification(event) -> dict:
    said = providers.STATUS_LABELS.get(event.event_type, event.event_type)
    decision = getattr(event, "decision", None)  # lligada o descartada a mà: ja no és a revisar
    if decision:
        result = decision.get_outcome_display()
    elif event.result == ProviderEvent.Result.PROCESSED:
        result = _("Signatura comprovada")
    else:
        result = event.get_result_display()
    return _step(
        event.received_at, _("Notificació rebuda"), " · ".join(str(t) for t in (said, result) if t)
    )


def _reviews(attempt, names) -> list[dict]:
    closures = list(attempt.review_closures.select_related("closed_by__person"))
    notes = _notes(closures) if names else {}
    return [
        _step(
            closure.closed_at,
            _("Revisat"),
            _("Decisió: %(outcome)s") % {"outcome": closure.get_outcome_display()},
            by=names and closure.closed_by.person,
            note=notes.get(str(closure.pk), ""),
        )
        for closure in closures
    ]


def _reconciliations(payment, names) -> list[dict]:
    """Les conciliacions que van portar aquest pagament al banc: la transferència casada amb el
    càrrec, la liquidació del proveïdor (o de la remesa) o el seu ingrés casat (no la devolució ni
    el retorn, que també són moviments del pagament)."""
    own = Q(matched_charges=payment.charge_id, confirmed_at__gte=payment.created_at)
    if hasattr(payment, "cancellation"):  # una de posterior és d'un altre pagament
        own &= Q(confirmed_at__lte=payment.cancellation.cancelled_at)
    income = Movement.objects.filter(payment=payment, kind=Movement.Kind.INCOME)
    found = Reconciliation.objects.filter(
        own | Q(settlement__items__payment=payment) | Q(matched_movements__in=income)
    ).distinct()
    steps = []
    for row in found.select_related("confirmed_by__person", "undo__undone_by__person"):
        steps.append(_step(row.confirmed_at, _("Conciliat"), by=names and row.confirmed_by.person))
        if hasattr(row, "undo"):
            steps.append(
                _step(
                    row.undo.undone_at,
                    _("Conciliació desfeta"),
                    stopped=True,
                    by=names and row.undo.undone_by.person,
                )
            )
    return steps
