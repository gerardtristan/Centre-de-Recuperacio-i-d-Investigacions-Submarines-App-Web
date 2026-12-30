"""Devolucions que fa el club (T-M05b-13; P-M05b-G; RN-M05b-17; RN-T11; CA-M05b-21 i CA-M05b-22).

El tresorer (B5) torna tot o part d'un pagament amb motiu. Targeta, i Bizum si el proveïdor ho
admet: per l'adaptador, amb la clau de la devolució. La resta (transferència, domiciliació,
Bizum sense devolució al proveïdor): el tresorer la fa des del banc i aquí la registra (P-228).

Idempotent per la clau (P-118, P-119): la devolució es desa «pendent» en una transacció pròpia
abans de fer res més. Si després alguna cosa falla, un reintent amb la mateixa clau la troba, el
proveïdor torna la mateixa devolució (CA-M05b-22) i la 04 només l'apunta una vegada, perquè
l'apunt, la crida al proveïdor i el «feta» van a la mateixa transacció.

Devolució total → càrrec «anul·lat» i rebut anul·lat amb una nota; parcial → el càrrec
continua «pagat» (RN-M05b-17). Si és una quota tornada del tot, qui edita les quotes rep l'avís
per decidir què passa amb el soci (P-251 C, decisió 131). El pagador en rep un
correu, sense el motiu, i el rebut porta anotades les devolucions fetes (P-229 A).
"""

from uuid import UUID, uuid4

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, charges, mail
from apps.core.models import Charge, Payment, validate_cents
from apps.core.permissions import has_perm
from apps.members import fees as member_fees
from apps.members import recipients
from apps.treasury import reconciliation
from apps.treasury import services as treasury

from .attempts import MAY_BE_CHARGED
from .models import PaymentAttempt, Receipt, ReceiptCancellation, RefundRequest
from .providers import get_provider

REFUND = "payments.refund"  # B5, «Fer devolucions» (M05b-4)
REFUNDED = "payments.refunded"
DISCARDED = "payments.refund_discarded"
PROPOSED_AGAIN = "payments.refund_proposed_again"
OWN_REJECTED = "payments.own_charge_rejected"
PAYER_TEMPLATE = "devolucio-feta"
Channel, Status = RefundRequest.Channel, RefundRequest.Status


class RefundRejected(ValidationError):
    """La devolució no es pot fer: import, motiu, estat del càrrec o una clau ja feta servir."""


def reject_own(charge: Charge, *, by) -> None:
    """P-1274: ningú no torna, descarta ni anul·la un càrrec seu. Es crida abans d'obrir cap
    transacció, perquè l'intent quedi al registre."""
    if charge.person_id == by.person_id:
        audit.record(OWN_REJECTED, actor=by, target=charge)
        raise RefundRejected(
            _(
                "Ningú no pot tornar, descartar ni anul·lar un càrrec seu. Ho ha de fer una altra "
                "persona amb permís."
            )
        )


def refund(payment: Payment, amount_cents: int, *, reason: str, key: UUID, by) -> RefundRequest:
    """Torna `amount_cents` del pagament i torna la devolució feta. Amb una clau que ja està
    feta, la torna sense fer res més; amb una de pendent (un error abans), la completa. Un error
    del proveïdor deixa la devolució pendent: es torna a provar amb la mateixa clau."""
    if not has_perm(by, REFUND, write=True):
        raise Http404
    reject_own(payment.charge, by=by)
    try:
        validate_cents(amount_cents)
    except ValidationError as error:
        raise RefundRejected(error.messages) from None
    reason = (reason or "").strip()
    if not reason:
        raise RefundRejected(_("Una devolució necessita el motiu."))
    request = _request(payment, amount_cents, reason, key, by)
    if request.status == Status.DONE:
        return request
    return _complete(request, by)


@transaction.atomic
def _request(payment, amount_cents, reason, key, by) -> RefundRequest:
    """La devolució d'aquesta clau, o una de nova «pendent». El pany del pagament fa que dues
    devolucions alhora no passin juntes de l'import cobrat (RN-T11)."""
    payment = Payment.objects.select_for_update().select_related("charge").get(pk=payment.pk)
    request = RefundRequest.objects.filter(key=key).first()
    if request is not None:
        if (request.payment_id, request.amount_cents) != (payment.pk, amount_cents):
            raise RefundRejected(_("Aquesta clau ja és d'una altra devolució."))
        if request.status == Status.DISCARDED:
            raise RefundRejected(_("Aquesta devolució està descartada: fes-ne una de nova."))
        return request
    if payment.charge.status != Charge.Status.PAID:
        raise RefundRejected(_("Només es torna un pagament d'un càrrec «pagat»."))
    if _refunded(payment) + amount_cents > payment.amount_cents:
        raise RefundRejected(_("La suma de les devolucions passaria de l'import cobrat."))
    return RefundRequest.objects.create(
        key=key,
        payment=payment,
        amount_cents=amount_cents,
        reason=reason,
        channel=_channel(payment),
        requested_by=by,
    )


@transaction.atomic
def _complete(request: RefundRequest, by) -> RefundRequest:
    """L'apunt a la 04, el càrrec, el rebut, el proveïdor i «feta», tot o res. El proveïdor va
    l'últim: si la 04 rebutja l'apunt, no es torna res; si el proveïdor falla, l'apunt es desfà i
    la devolució queda pendent; si falla després, el reintent rep del proveïdor la mateixa
    devolució (la clau) i l'apunta."""
    request = (
        RefundRequest.objects.select_for_update()
        .select_related("payment__charge")
        .get(pk=request.pk)
    )
    if request.status == Status.DONE:
        return request
    if request.status == Status.DISCARDED:  # l'han descartada mentre es tornava a provar (P-250)
        raise RefundRejected(_("Aquesta devolució està descartada: fes-ne una de nova."))
    payment = request.payment
    treasury.record_refund(
        payment, request.amount_cents, reason=request.reason, by=by, refund_id=request.key
    )
    total = _refunded(payment, done_only=True) + request.amount_cents == payment.amount_cents
    if total:
        charges.cancel(payment.charge, request.reason, by=by)
        _cancel_receipt(payment.charge, request.reason)
        fee = getattr(payment.charge, "annual_fee", None)
        if fee is not None:  # P-251 C: el soci i el carnet no canvien sols (decisió 040)
            member_fees.notify_fee_editors(fee, member_fees.NOTICE_REFUNDED)
    if request.channel == Channel.PROVIDER:
        done = get_provider().refund(payment, request.amount_cents, request.key)
        request.provider_refund_id = done.external_id
    request.status, request.done_at = Status.DONE, timezone.now()
    request.save(update_fields=["status", "done_at", "provider_refund_id"])
    audit.record(
        REFUNDED,
        actor=by,
        target=payment.charge,
        reason=request.reason,
        details={
            "payment": payment.pk,
            "amount_cents": request.amount_cents,
            "channel": request.channel,
            "total": total,
        },
    )
    _mail_payer(request, total)
    return request


def _mail_payer(request: RefundRequest, total: bool) -> None:
    """P-M05b-G, pas 4 (P-229 A): l'import tornat, el concepte i què passa amb el rebut. El motiu,
    no: és text lliure del tresorer."""
    charge = request.payment.charge
    to = recipients.email_for(charge.person)
    if not to:
        return
    receipt = _receipts(charge).last()
    context = {
        "concept": charge.concept,
        "amount": charges.euros(request.amount_cents),
        "provider": request.channel == Channel.PROVIDER,
        "total": total,
        "number": receipt.number if receipt else "",
    }
    mail.queue_email(PAYER_TEMPLATE, to=to, person=charge.person, context=context)


def _collecting(charge_ids):
    """Els intents que potser ja han cobrat algun d'aquests càrrecs. Una transferència anunciada que
    no ha arribat no hi compta, com a la RN-M02-37."""
    rows = PaymentAttempt.objects.filter(charge__in=charge_ids, status__in=MAY_BE_CHARGED)
    method, status = PaymentAttempt.Method.TRANSFER, PaymentAttempt.Status.IN_PROGRESS
    return rows.exclude(method=method, status=status)


def charges_to_void():
    """P-1258 (A): els càrrecs pendents que ja no s'han de pagar (`charges.unpayable`) i que esperen
    el tresorer: o hi casa la transferència bona, o els anul·la (`void_charge`)."""
    pending = Charge.objects.filter(status=Charge.Status.PENDING)
    return idle(pending.filter(pk__in=charges.unpayable(pending.values("pk"))))


def idle(found):
    """D'una consulta de càrrecs, els que cap pagament en curs o «a revisar» no pot haver cobrat."""
    return found.exclude(pk__in=_collecting(found).values("charge"))


def void_charge(charge: Charge, *, reason: str, by) -> Charge:
    """P-1258 i P-1256 (A; decisió 132): el tresorer (B5) anul·la, amb motiu i registre, un càrrec
    pendent que ningú no ha de pagar, el d'un reforç que l'alumne no paga o el del material d'una
    inscripció cancel·lada (P-1396; quins, ho diu `refund_views.waiting`). Mai un de pagat o en una
    remesa, ni si un pagament en curs, «a revisar» o una transferència per confirmar potser
    ja l'ha cobrat."""
    if not has_perm(by, REFUND, write=True):
        raise Http404
    reject_own(charge, by=by)
    reconciliation.refresh()  # abans de bloquejar el càrrec, com `attempts.uncollectable`
    with transaction.atomic():
        locked = Charge.objects.select_for_update().get(pk=charge.pk)
        if locked.status != Charge.Status.PENDING:
            raise RefundRejected(_("Aquest càrrec ja no està pendent de pagament."))
        if _collecting([locked.pk]).exists() or reconciliation.proposed_charges([locked.pk]):
            raise RefundRejected(
                _(
                    "Aquest càrrec té un pagament en curs, per revisar o per confirmar: resol-lo "
                    "abans d'anul·lar-lo."
                )
            )
        return charges.cancel(locked, (reason or "").strip(), by=by)


def done(charge: Charge) -> list[tuple]:
    """Les devolucions fetes d'un càrrec, (dia, cèntims), per anotar-les al rebut (RN-M05b-17)."""
    rows = RefundRequest.objects.filter(payment__charge=charge, status=Status.DONE)
    return list(rows.order_by("done_at").values_list("done_at", "amount_cents"))


def discard(request: RefundRequest, *, reason: str, by) -> RefundRequest:
    """Descarta amb motiu una devolució que s'ha quedat pendent (P-250, decisió 095): deixa de
    comptar per al límit de l'import (RN-T11) i la seva clau ja no es pot completar. No apunta
    res a la 04 ni crida el proveïdor. Una del proveïdor, el tresorer l'ha de comprovar abans al
    proveïdor: si s'hagués fet, descartar-la la deixaria sense apuntar. Només B5."""
    if not has_perm(by, REFUND, write=True):
        raise Http404
    reject_own(request.payment.charge, by=by)
    reason = (reason or "").strip()
    if not reason:
        raise RefundRejected(_("Per descartar una devolució cal un motiu."))
    return _discard(request, reason, by)


@transaction.atomic
def _discard(request: RefundRequest, reason: str, by) -> RefundRequest:
    request = RefundRequest.objects.select_for_update().get(pk=request.pk)
    if request.status != Status.PENDING:
        raise RefundRejected(_("Només es descarta una devolució pendent."))
    request.status, request.discarded_at = Status.DISCARDED, timezone.now()
    request.discarded_by, request.discard_reason = by, reason
    request.save(update_fields=["status", "discarded_at", "discarded_by", "discard_reason"])
    audit.record(
        DISCARDED,
        actor=by,
        target=request.payment.charge,
        reason=reason,
        details={"payment": request.payment_id, "amount_cents": request.amount_cents},
    )
    return request


def _refunded(payment: Payment, *, done_only=False) -> int:
    """Cèntims ja tornats o en curs de tornar d'aquest pagament."""
    rows = RefundRequest.objects.filter(payment=payment).exclude(status=Status.DISCARDED)
    if done_only:
        rows = rows.filter(status=Status.DONE)
    return rows.aggregate(total=Sum("amount_cents"))["total"] or 0


def refundable(charge: Charge) -> int:
    """Cèntims dels pagaments vigents d'un càrrec que encara no s'han tornat: l'import d'una
    proposta. Una devolució pendent no compta com a tornada, perquè encara es pot descartar
    (P-250); fer-les totes dues no pot passar mai del cobrat (RN-T11)."""
    payments = charges.active_payments(charge)
    return sum(p.amount_cents - _refunded(p, done_only=True) for p in payments)


def refund_proposal(proposal, charge: Charge, *, reason: str, by) -> RefundRequest:
    """Fa la devolució d'una proposta del 02 o del 06 amb la seva clau. Si ja es va començar, la
    continua; si es va descartar (P-250), en fa una de nova. Si després de la proposta se n'ha
    tornat una part, només torna la resta, i la proposta en guarda l'import."""
    if not has_perm(by, REFUND, write=True):
        raise Http404
    reject_own(charge, by=by)
    request = RefundRequest.objects.filter(key=proposal.refund_key).first()
    if request is not None and request.status != Status.DISCARDED:
        return refund(request.payment, request.amount_cents, reason=reason, key=request.key, by=by)
    charge.refresh_from_db(fields=["status"])
    payments = charges.active_payments(charge)
    if charge.status != Charge.Status.PAID or len(payments) != 1:
        raise RefundRejected(
            _(
                "El pagament d'aquest càrrec ja s'ha tornat o s'ha desfet: no hi ha res per "
                "tornar. Descarta la proposta."
            )
        )
    if request is not None:
        proposal.refund_key = uuid4()
    proposal.amount_cents = min(proposal.amount_cents, refundable(charge))
    proposal.save(update_fields=["refund_key", "amount_cents"])
    return refund(payments[0], proposal.amount_cents, reason=reason, key=proposal.refund_key, by=by)


def propose_again(proposal, charge: Charge) -> bool:
    """P-1258 (A; decisió 132): una proposta del 02 o del 06 que es va descartar perquè el pagament
    s'havia desfet torna a «proposada», amb clau i import nous, quan després entra el pagament bo.
    La decisió anterior queda al registre. Fals si no toca: la proposta és oberta o feta, o cap
    pagament vigent no és posterior a la decisió. Dins la transacció de qui la crida."""
    proposal = type(proposal).objects.select_for_update().get(pk=proposal.pk)
    if proposal.status != proposal.Status.REJECTED or charge.status != Charge.Status.PAID:
        return False
    payments = charges.active_payments(charge)
    amount = refundable(charge)
    if not amount or all(p.created_at <= proposal.decided_at for p in payments):
        return False
    proposal.status, proposal.refund_key = proposal.Status.PROPOSED, uuid4()
    proposal.amount_cents, proposal.decided_by, proposal.decided_at = amount, None, None
    proposal.save(
        update_fields=["status", "refund_key", "amount_cents", "decided_by", "decided_at"]
    )
    audit.record(
        PROPOSED_AGAIN,
        actor=audit.system("payments"),
        target=charge,
        details={"amount_cents": amount},
    )
    return True


def _channel(payment: Payment) -> str:
    method = Payment.Method
    if payment.method == method.CARD:
        return Channel.PROVIDER
    if payment.method == method.BIZUM and get_provider().capabilities().refund_bizum:
        return Channel.PROVIDER
    return Channel.BANK


def _receipts(charge: Charge):
    """Els rebuts dels intents pagats del càrrec."""
    paid = PaymentAttempt.objects.filter(charge=charge, status=PaymentAttempt.Status.PAID)
    return Receipt.objects.filter(attempt__in=paid).order_by("pk")


def _cancel_receipt(charge: Charge, reason: str) -> None:
    """RN-M05b-17: el rebut de l'intent pagat queda anul·lat amb una nota; no s'esborra."""
    receipt = _receipts(charge).filter(cancellation__isnull=True).first()
    if receipt is not None:
        ReceiptCancellation.objects.create(receipt=receipt, note=_("Devolució: %s") % reason)
