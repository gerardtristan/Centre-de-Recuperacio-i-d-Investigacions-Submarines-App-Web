"""El nom i el NIF del client d'una factura feta a mà, si és una persona, passat el termini legal
(ENC-052; P-1075 A, decisió 130; RN-M09-31). Com els proveïdors (`apps/expenses/retention.py`, amb
el mateix interruptor apagat): sis anys des del 31/12 de l'any de l'última factura d'aquell client.

La identitat del client que és una persona de la plataforma no és a la factura: la bloqueja i la
destrueix la base comuna (`locked_data`).
"""

import logging
from collections import defaultdict

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, locked_data
from apps.core.normalization import normalize_document
from apps.expenses.retention import audit_details, is_person, limit_after
from apps.expenses.services import PAY

from .models import Invoice

DESTROYED = "invoicing.customer_identity_destroyed"
ACTOR = audit.system("invoicing.destroy_expired_identities")
# Una de demanada o fallida encara es pot emetre: sortiria a nom de la referència.
CLOSED = (Invoice.Status.ISSUED, Invoice.Status.ABANDONED)

logger = logging.getLogger(__name__)


def destroy_expired(today=None) -> int:
    """Torna de quants clients s'ha substituït la identitat a totes les seves factures. Els
    números, les dates i els imports no canvien. Cada client, en la seva transacció: un que falla
    no atura els altres. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    clients, destroyed, unrecognised = defaultdict(list), 0, []
    manual = Invoice.objects.filter(customer_person__isnull=True).order_by("pk")
    for pk, tax_id in manual.values_list("pk", "customer_tax_id"):
        clients[normalize_document(tax_id)].append(pk)
    for tax_id, pks in clients.items():
        ref = f"CLI-{pks[0]:04d}"  # la mateixa a totes les factures del client
        person = is_person(tax_id)
        if person is False:
            continue
        try:
            with transaction.atomic():
                # Es tornen a llegir, bloquejades: una altra execució les pot haver tocat.
                invoices = list(manual.select_for_update().filter(pk__in=pks))
                if invoices[0].customer_tax_id == ref:
                    continue
                last = max(i.issued_on or timezone.localdate(i.created_at) for i in invoices)
                limit = limit_after(last)
                if today <= limit or any(i.status not in CLOSED for i in invoices):
                    continue
                if person is None:
                    unrecognised += pks
                    continue
                for invoice in invoices:
                    invoice.customer_name = invoice.customer_tax_id = ref
                    invoice.save(update_fields=["customer_name", "customer_tax_id"])
                    details = audit_details(ref, limit)
                    audit.record(DESTROYED, actor=ACTOR, target=invoice, details=details)
            destroyed += 1
        except Exception:
            logger.exception("Destrucció de la identitat del client de la factura %s", pks[0])
    if unrecognised:
        numbers = ", ".join(str(pk) for pk in sorted(unrecognised))
        locked_data.notify_kept(
            PAY,
            _(
                "Factures fetes a mà amb el termini de conservació vençut i un NIF que no es "
                "reconeix (núm. intern %(numbers)s). No s'hi ha tocat res."
            )
            % {"numbers": numbers},
        )
    return destroyed
