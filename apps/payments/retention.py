"""Destrucció de les dades d'un mandat que ja no val (ENC-053; P-1077 A, decisió 130; L-M05a-05 i
L-M05a-06).

Passats els anys de l'ajust `core.locked_data_retention_years` des que el mandat va deixar de valer
(revocat, substituït, caducat o bloquejat) o, si és posterior, de l'últim rebut o retorn, comptats
fins al 31/12 com la resta de registres econòmics (`apps.core.locked_data`), es destrueixen:

- la fila de `MandateBankAccount` sencera: l'IBAN xifrat, el país i els quatre darrers dígits;
- el nom del titular.

El mandat es queda, amb la referència i les dates: `mandates.next_reference` els compta per no
repetir cap referència. Mai no es toca un mandat actiu. Un que encara té un rebut en una remesa
oberta, o del qual no se sap quan va deixar de valer, tampoc: surt comptat en un avís a la safata
de qui gestiona els mandats.

No es pot desfer. Només amb `EXPIRED_MANDATE_DATA_DESTROY_ENABLED` encès; no s'encén a producció
sense el sí escrit del propietari (decisió 130) ni abans de confirmar el termini amb el banc
[A verificar] (checklist H8).
"""

import datetime
import logging

from django.conf import settings
from django.db import transaction
from django.db.models import Max, Min, Q
from django.utils import timezone
from django.utils.translation import ngettext

from apps.core import audit, locked_data
from apps.core.models import AuditEntry

from .models import DirectDebitItem, DirectDebitRemittance, MandateBankAccount, SepaMandate

DESTROYED = "payments.mandate.data_destroyed"
ORIGIN = "payments.destroy_expired_mandate_data"
# Tots els camins que treuen un mandat d'«actiu»; cap no l'hi torna.
ENDED = ("payments.mandate.revoked", "payments.mandate.expired", "payments.mandate.blocked")
VIEW, MANAGE = "payments.mandates.view", "payments.mandates.revoke"  # A4 i A6
CLOSED = (DirectDebitRemittance.Status.SETTLED, DirectDebitRemittance.Status.CANCELLED)

logger = logging.getLogger(__name__)


def expires_on(mandate: SepaMandate) -> datetime.date | None:
    """Últim dia que es conserven les dades. None si no se sap quan va deixar de valer."""
    # La primera entrada: esborrar la persona d'un mandat ja caducat no torna a començar el termini.
    ended = AuditEntry.objects.filter(
        action__in=ENDED, target_type=SepaMandate._meta.label_lower, target_id=str(mandate.pk)
    ).aggregate(first=Min("created_at"))["first"]
    if ended is None:
        return None
    used = DirectDebitItem.objects.filter(mandate=mandate).aggregate(
        collected=Max("remittance__collection_date"), returned=Max("returned_on")
    )
    days = (timezone.localdate(ended), mandate.last_collection_on, *used.values())
    last = max(day for day in days if day is not None)
    return datetime.date(last.year + locked_data.retention_years(), 12, 31)


def destroy_expired(today: datetime.date | None = None) -> tuple[int, int]:
    """Destrueix l'IBAN i el titular dels mandats amb el termini vençut. Cada un, en la seva
    transacció i amb una entrada al registre amb la referència: un que falla no atura els altres.
    Torna quants n'ha destruït i quants de vençuts n'ha deixat. Idempotent."""
    if not settings.EXPIRED_MANDATE_DATA_DESTROY_ENABLED:
        return 0, 0
    today = today or timezone.localdate()
    years = locked_data.retention_years()
    candidates = SepaMandate.objects.exclude(status=SepaMandate.Status.ACTIVE).filter(
        Q(bank_account__isnull=False) | ~Q(holder_name=""),
        signed_at__year__lt=today.year - years,  # signat més tard, segur que no ha vençut
    )
    destroyed = kept = 0
    for pk in list(candidates.order_by("pk").values_list("pk", flat=True)):
        try:
            with transaction.atomic():
                # Primer es bloqueja i després es torna a mirar: una altra execució l'ha pogut fer.
                mandate = SepaMandate.objects.select_for_update().get(pk=pk)
                if not candidates.filter(pk=pk).exists():
                    continue
                limit = expires_on(mandate)
                if limit is not None and today <= limit:
                    continue
                items = DirectDebitItem.objects.filter(mandate=mandate)
                if limit is None or items.exclude(remittance__status__in=CLOSED).exists():
                    kept += 1
                    continue
                MandateBankAccount.objects.filter(mandate=mandate).delete()
                mandate.holder_name = ""
                mandate.save(update_fields=["holder_name"])
                audit.record(
                    DESTROYED,
                    actor=audit.system(ORIGIN),
                    target=mandate,
                    details={"reference": mandate.reference, "retention_years": years},
                )
            destroyed += 1
        except Exception:
            logger.exception("Destrucció de les dades del mandat %s", pk)
    if kept:
        text = ngettext(
            "%(count)s mandat amb el termini de conservació vençut conserva l'IBAN i el titular: "
            "té un rebut en una remesa oberta o no se sap quan va deixar de valer.",
            "%(count)s mandats amb el termini de conservació vençut conserven l'IBAN i el titular: "
            "tenen un rebut en una remesa oberta o no se sap quan van deixar de valer.",
            kept,
        ) % {"count": kept}
        logger.warning(text)
        locked_data.notify_kept(MANAGE, text, view="administration:payments_mandates", perm=VIEW)
    return destroyed, kept
