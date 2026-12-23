"""Els paquets de justificació, passat el termini legal (P-1211 A, decisió 131; RN-M09-31).

El ZIP porta els documents de les despeses i un llistat amb el nom dels proveïdors. Es destrueix
quan la sol·licitud és tancada o denegada, ha vençut el termini comptat des d'aquell dia i a cap
tercer que hi surt no li queda termini (`expenses.retention.documents_expired`). Els totals, les
despeses, els imports i les versions enviades es queden. Un paquet només d'empreses no es toca.

Apagat per defecte: no es pot desfer (`EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED`).
"""

import logging

from django.conf import settings
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.core import audit, files
from apps.expenses.models import Expense
from apps.expenses.retention import documents_expired, limit_after

from .justification import FINISHED
from .models import JustificationPackage

ACTOR = audit.system("grants.destroy_expired_packages")

logger = logging.getLogger(__name__)


def destroy_expired_packages(today=None) -> int:
    """Torna quants paquets ha destruït. Un que falla no atura els altres i es torna a provar
    l'endemà. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    destroyed = 0
    finished = JustificationPackage.objects.filter(
        application__status__in=FINISHED, file__deleted_at__isnull=True
    ).annotate(finished_at=Max("application__transitions__at"))
    for package in finished.select_related("file").order_by("pk"):
        try:
            if today <= limit_after(timezone.localdate(package.finished_at)):
                continue
            expenses = Expense.objects.filter(pk__in=[i["expense"] for i in package.items])
            if not documents_expired(expenses, today):
                continue
            with transaction.atomic():
                files.destroy(package.file, actor=ACTOR)
            destroyed += 1
        except Exception:
            logger.exception("Destrucció del paquet de justificació %s", package.pk)
    return destroyed
