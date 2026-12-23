"""El nom i el NIF del client d'una factura feta a mà, si és una persona, passat el termini legal
(ENC-052; P-1075 A, decisió 130; RN-M09-31). Com els proveïdors (`apps/expenses/retention.py`, amb
el mateix interruptor apagat): sis anys des del 31/12 de l'any de l'última factura d'aquell client.

La identitat del client que és una persona de la plataforma no és a la factura: la bloqueja i la
destrueix la base comuna (`locked_data`).
"""

from collections import defaultdict

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit
from apps.core.normalization import normalize_document
from apps.expenses.retention import (
    audit_details,
    is_person,
    limit_after,
    notify_unrecognised,
)

from .models import Invoice

DESTROYED = "invoicing.customer_identity_destroyed"
ACTOR = audit.system("invoicing.destroy_expired_identities")
# Una de demanada o fallida encara es pot emetre: sortiria a nom de la referència.
CLOSED = (Invoice.Status.ISSUED, Invoice.Status.ABANDONED)


def destroy_expired(today=None) -> int:
    """Torna de quants clients s'ha substituït la identitat a totes les seves factures. Els
    números, les dates i els imports no canvien. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    clients, destroyed, unrecognised = defaultdict(list), 0, []
    with transaction.atomic():
        manual = Invoice.objects.select_for_update().filter(customer_person__isnull=True)
        for invoice in manual.order_by("pk"):
            clients[normalize_document(invoice.customer_tax_id)].append(invoice)
        for tax_id, invoices in clients.items():
            ref = f"CLI-{invoices[0].pk:04d}"  # la mateixa a totes les factures del client
            person = is_person(tax_id)
            if person is False or invoices[0].customer_tax_id == ref:
                continue
            last = max(i.issued_on or timezone.localdate(i.created_at) for i in invoices)
            limit = limit_after(last)
            if today <= limit or any(i.status not in CLOSED for i in invoices):
                continue
            if person is None:
                unrecognised += [invoice.pk for invoice in invoices]
                continue
            for invoice in invoices:
                invoice.customer_name = invoice.customer_tax_id = ref
                invoice.save(update_fields=["customer_name", "customer_tax_id"])
                audit.record(
                    DESTROYED, actor=ACTOR, target=invoice, details=audit_details(ref, limit)
                )
            destroyed += 1
    if unrecognised:
        numbers = ", ".join(str(pk) for pk in sorted(unrecognised))
        notify_unrecognised(
            _(
                "Factures fetes a mà amb el termini de conservació vençut i un NIF que no es "
                "reconeix (núm. intern %(numbers)s). No s'hi ha tocat res."
            )
            % {"numbers": numbers}
        )
    return destroyed
