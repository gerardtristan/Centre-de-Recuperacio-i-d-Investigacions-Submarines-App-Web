"""El nom i el NIF del client d'una factura feta a mà, si és una persona, passat el termini legal
(ENC-052; P-1075 A, decisió 130; RN-M09-31). Com els proveïdors (`apps/expenses/retention.py`, amb
el mateix interruptor apagat): sis anys des del 31/12 de l'any de l'última factura d'aquell client.
Després, també el PDF de les factures, que porta el nom a dins (`destroy_pdfs`; P-1211 A, decisió
131). El registre d'activitat no en desa mai el nom ni el NIF.

La identitat del client que és una persona de la plataforma no és a la factura: la bloqueja i la
destrueix la base comuna (`locked_data`).
"""

import logging
from collections import defaultdict

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, files, locked_data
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
            actor=ACTOR,
            kind=Invoice,
            pks=unrecognised,
        )
    return destroyed


def destroy_pdfs(today=None) -> int:
    """Destrueix el PDF de les factures d'un client amb la identitat ja destruïda; torna quants. La
    factura es queda amb el número, els imports i les dates. Un que falla no atura els altres i es
    torna a provar l'endemà. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    destroyed = 0
    invoices = Invoice.objects.filter(
        customer_person__isnull=True,
        customer_tax_id__startswith="CLI-",
        customer_name=F("customer_tax_id"),
        pdf_file__deleted_at__isnull=True,
        pdf_file__isnull=False,
    )
    for invoice in invoices.select_related("pdf_file").order_by("pk"):
        try:
            if today <= limit_after(invoice.issued_on or timezone.localdate(invoice.created_at)):
                continue
            with transaction.atomic():
                files.destroy(invoice.pdf_file, actor=ACTOR)
            destroyed += 1
        except Exception:
            logger.exception("Destrucció del PDF de la factura %s", invoice.pk)
    return destroyed
