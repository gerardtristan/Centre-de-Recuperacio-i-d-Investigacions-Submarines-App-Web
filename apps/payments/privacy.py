"""La part dels pagaments de l'esborrat RGPD i de l'exportació (L-M05a-06; decisions 044, 028 i
058). Es registra a `apps.core.privacy` des de `apps.py`: ni el nucli ni el M01 importen els
pagaments.

- **Esborrat:** els mandats de la persona passen a «bloquejat», amb una entrada al registre per a
  cadascun. No s'esborra res: l'IBAN xifrat i el titular es conserven fins al final del termini
  (044; els destrueix `retention`, si l'interruptor és encès). Un mandat bloquejat no es fa servir,
  no es revoca ni es reactiva (cap servei no treballa amb mandats que no siguin actius). Si
  l'administració l'havia revocat, el motiu que hi va escriure passa a la referència, al mandat i
  al registre d'activitat (`audit_reasons`; P-1222 A, decisió 131). Els motius fixos es queden.
- **Exportació:** els mandats amb l'IBAN emmascarat i el mètode de la quota; mai l'IBAN sencer.
"""

from django.db import transaction
from django.utils.translation import gettext as _

from apps.core import audit
from apps.core.models import AuditEntry, Charge

from . import mandates, processing
from .models import (
    DirectDebitItem,
    FeePaymentPreference,
    PaymentAttempt,
    ProviderEventDecision,
    Receipt,
    ReceiptCancellation,
    RefundRequest,
    ReviewClosure,
    SepaMandate,
)

REASON = "esborrat de dades personals (L-M05a-06)"
# Els motius que posa la plataforma: no són text lliure.
FIXED_REASONS = ("", SepaMandate.REPLACED, mandates.MEMBER_REQUEST, mandates.MEMBER_LEFT)


def _mandates(person):
    return SepaMandate.objects.filter(member__person=person).order_by("signed_at", "pk")


def export(person) -> dict:
    preference = FeePaymentPreference.objects.filter(member__person=person).first()
    return {
        "metode_quota": preference.get_method_display() if preference else None,
        "mandats": [
            {
                "referencia": mandate.reference,
                "estat": mandate.get_status_display(),
                # Buits si ja s'han destruït (`retention`); el compte, «ES … 1234».
                "titular": mandate.holder_name or None,
                "compte": str(mandate.bank_account) if hasattr(mandate, "bank_account") else None,
                "signat_el": mandate.signed_at,
                "revocat_el": mandate.revoked_at,
            }
            for mandate in _mandates(person).select_related("bank_account")
        ],
    }


@transaction.atomic
def anonymise(person, *, by, request=None) -> None:
    for mandate in _mandates(person).select_for_update().exclude(status=SepaMandate.Status.BLOCKED):
        old = mandate.status
        mandate.status = SepaMandate.Status.BLOCKED
        mandate.save(update_fields=["status"])
        audit.record(
            "payments.mandate.blocked",
            actor=by,
            target=mandate,
            field="status",
            old=old,
            new=SepaMandate.Status.BLOCKED,
            reason=REASON,
            details={"reference": mandate.reference},
            request=request,
        )
    _mandates(person).exclude(revoked_reason__in=FIXED_REASONS).update(
        revoked_reason=person.anonymous_ref
    )


def audit_targets(person) -> dict:
    """Els tancaments d'«a revisar» dels seus càrrecs (T-M05b-16b i P-406): la nota és text
    lliure. Els mandats no: es bloquegen, no s'anonimitzen; del registre només en surt el motiu
    escrit a mà (`audit_reasons`)."""
    closures = ReviewClosure.objects.filter(attempt__charge__person=person)
    # P-406: els tancaments dels càrrecs «a revisar» sense intent són sobre l'entrada que tanquen.
    reviews = AuditEntry.objects.filter(
        action=processing.TO_REVIEW,
        target_type=Charge._meta.label_lower,
        target_id__in=[str(pk) for pk in person.charges.values_list("pk", flat=True)],
    )
    # P-935 (T-DX-266): el motiu d'una notificació lligada a un càrrec seu.
    linked = ProviderEventDecision.objects.filter(payment__charge__person=person)
    return {
        ReviewClosure._meta.label_lower: list(closures.values_list("pk", flat=True)),
        AuditEntry._meta.label_lower: list(reviews.values_list("pk", flat=True)),
        ProviderEventDecision._meta.label_lower: list(linked.values_list("pk", flat=True)),
    }


def audit_reasons(person) -> dict:
    """Els mandats revocats amb un motiu escrit a mà, que `anonymise` ja ha substituït."""
    revoked = _mandates(person).filter(revoked_reason=person.anonymous_ref)
    return {SepaMandate._meta.label_lower: list(revoked.values_list("pk", flat=True))}


def economic_reasons(person) -> list[tuple]:
    """Els motius dels seus pagaments que se substitueixen passat el termini legal (P-1234 C). De
    les notes d'«a revisar», les de després de l'esborrat: la resta ja no hi és (`audit_targets`).
    """
    attempts = PaymentAttempt.objects.filter(charge__person=person)
    receipts = Receipt.objects.filter(attempt__in=attempts)
    refunds = RefundRequest.objects.filter(payment__charge__person=person)
    return [
        (attempts, ""),
        (receipts, ""),
        (ReceiptCancellation.objects.filter(receipt__in=receipts), "note"),
        (DirectDebitItem.objects.filter(attempt__in=attempts), ""),
        (refunds, "reason"),
        (refunds, "discard_reason"),
        (ReviewClosure.objects.filter(attempt__in=attempts), ""),
        (ProviderEventDecision.objects.filter(payment__charge__person=person), ""),
    ]


def records(person_id) -> list[tuple]:
    """Els que allarguen el termini legal: un intent, el tancament d'un «a revisar», un rebut
    anul·lat o una devolució poden ser d'anys després del cobrament."""
    attempts = PaymentAttempt.objects.filter(charge__person=person_id)
    closed, cancelled = "review_closures__closed_at", "receipt__cancellation__cancelled_at"
    refunds = RefundRequest.objects.filter(payment__charge__person=person_id)
    return [
        (attempts, "updated_at", closed, cancelled),
        (refunds, "created_at", "done_at", "discarded_at"),
    ]


def describe(person) -> list[str]:
    if _mandates(person).exclude(status=SepaMandate.Status.BLOCKED).exists():
        return [_("Els mandats de domiciliació es bloquegen: no es fan servir ni s'esborren.")]
    return []
