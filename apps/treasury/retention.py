"""El concepte de les línies de l'extracte del banc, passat el termini legal (ENC-101; P-1235 A,
decisió 132; RN-M09-31), i el motiu escrit en excloure-les (ENC-113; P-1263 A, decisió 133) i en
desfer-ho (ENC-179; MAN-83, decisió 137).

El concepte és text lliure del banc i pot portar el nom de qui paga; no se sap quin tros ho és, i
per això es buida sencer. El termini és el dels altres registres econòmics
(`core.locked_data_retention_years`, 6 anys): des del 31/12 de l'any de la data de la línia o, si és
posterior, de l'últim canvi del seu estat. Queden la data, l'import, el saldo i una empremta amb
clau per no tornar-la a importar (`bank_statement.destroy_concepts`).

El motiu també és text lliure i pot citar algú. Es buida amb el concepte, a la línia i a cada
entrada «exclosa» del registre d'activitat: també les d'una exclusió ja desfeta i les d'una línia
exclosa més d'una vegada. Hi queda «Motiu destruït», perquè una línia exclosa sempre en porta un. El
de desfer l'exclusió només és al registre, i s'hi buida igual.

Una línia pendent o proposada encara necessita el concepte i no es toca mai. Les d'un extracte
desfet ja no es concilien: compta el dia que es va desfer.

Apagat per defecte: no es pot desfer (`EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED`).
"""

import datetime
import logging

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core import audit, locked_data
from apps.core.imports import bank_statement
from apps.core.models import ImportBatch

from .models import StatementLineState
from .reconciliation import EXCLUDED, EXCLUSION_UNDONE

ACTOR = audit.system("treasury.destroy_expired_concepts")
REASONS_DESTROYED = "treasury.exclusion_reasons_destroyed"
CLOSED = (StatementLineState.Status.RECONCILED, StatementLineState.Status.EXCLUDED)

logger = logging.getLogger(__name__)


def _expired(batch, before):
    """Les línies del lot amb el termini vençut, d'abans del dia `before`. Les seves files d'estat
    es bloquegen: desfer-ne la conciliació alhora s'espera, o ja la deixa fora d'aquí."""
    lines = batch.lines.filter(value_date__lt=before)
    if batch.status == ImportBatch.Status.UNDONE:
        old = timezone.localdate(batch.undone_at) < before
        return lines if old else lines.none()
    closed = StatementLineState.objects.select_for_update(of=("self",)).filter(
        statement_line__in=lines,
        status__in=CLOSED,
        updated_at__date__lt=before,
    )
    return lines.filter(pk__in=list(closed.values_list("statement_line", flat=True)))


def _destroy_reasons(batch, lines, details) -> None:
    """Després del concepte: la base de dades ho comprova (core/0129)."""
    states = StatementLineState.objects.filter(statement_line__in=lines)
    # `update` i no `save`: el dia de l'últim canvi de la línia no es toca.
    gone = ("", audit.DESTROYED_REASON)
    states.exclude(exclusion_reason__in=gone).update(exclusion_reason=audit.DESTROYED_REASON)
    ids = list(states.values_list("pk", flat=True))
    targets = {StatementLineState._meta.label_lower: ids}
    actions = (EXCLUDED, EXCLUSION_UNDONE)
    if count := sum(audit.destroy_exclusion_reasons(action, targets) for action in actions):
        details = {**details, "reasons": count}
        audit.record(REASONS_DESTROYED, actor=ACTOR, target=batch, details=details)


def destroy_expired_concepts(today=None) -> int:
    """Torna de quantes línies s'ha buidat el concepte; amb ell se'n va el motiu de l'exclusió. Un
    extracte que falla no atura els altres. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    years = locked_data.retention_years()
    before = datetime.date(today.year - years, 1, 1)
    destroyed = 0
    for batch in ImportBatch.objects.filter(kind=ImportBatch.Kind.BANK_STATEMENT).order_by("pk"):
        try:
            with transaction.atomic():
                lines, details = _expired(batch, before), {"retention_years": years}
                count = bank_statement.destroy_concepts(batch, lines, actor=ACTOR, details=details)
                _destroy_reasons(batch, lines, details)
            destroyed += count
        except Exception:
            logger.exception("Destrucció dels conceptes de l'extracte %s", batch.pk)
    return destroyed
