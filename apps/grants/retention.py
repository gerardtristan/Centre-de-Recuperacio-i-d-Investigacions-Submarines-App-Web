"""Els paquets de justificació, passat el termini legal (P-1211 A, decisió 131; RN-M09-31), i les
resolucions que no són el document de cap ingrés (ENC-179; MAN-84, decisió 137).

El ZIP porta els documents de les despeses i un llistat amb el nom dels proveïdors. Es destrueix
quan la sol·licitud és tancada o denegada, ha vençut el termini comptat des d'aquell dia i a cap
tercer que hi surt no li queda termini (`expenses.retention.documents_expired`). Els totals, les
despeses, els imports i les versions enviades es queden. Un paquet només d'empreses no es toca.

La resolució que és el document d'un ingrés és de `expenses.retention.destroy_income_documents`. La
d'un ajut denegat o tancat sense cap ingrés, ni anul·lat, es destrueix aquí, amb el termini comptat
des de l'últim canvi d'estat de la sol·licitud. Mentre no és tancada ni denegada, no es toca mai. Si
té algun ingrés, aquí només es destrueix la que una altra va substituir, i el termini compta des de
l'últim canvi d'estat o de l'últim ingrés, el que sigui posterior (P-1297 B, decisió 140); la vigent
no es toca.

Apagat per defecte: no es pot desfer (`EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED`).
"""

import logging

from django.conf import settings
from django.db import transaction
from django.db.models import Max, Q
from django.utils import timezone

from apps.core import audit, files
from apps.core.models import PrivateFile
from apps.expenses.models import Expense
from apps.expenses.retention import documents_expired, income_dates, limit_after

from .justification import FINISHED
from .models import GrantApplication, JustificationPackage

ACTOR = audit.system("grants.destroy_expired_packages")
RESOLUTION_ACTOR = audit.system("grants.destroy_expired_resolutions")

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


def _resolutions(application, incomes):
    """La vigent i, si se'n va desfer alguna, la substituïda, que cap camp ja no
    apunta (`services.resolve` posa el número de la sol·licitud al nom). Amb algun ingrés, ni la
    vigent ni la que en és el document."""
    kept = {application.resolution_file_id, *(i.document_file_id for i in incomes)} - {None}
    return PrivateFile.objects.filter(
        Q(pk=application.resolution_file_id)
        | Q(download_name__startswith=f"resolucio-ajut-{application.pk}."),
        kind=PrivateFile.Kind.GRANT_RESOLUTION,
        deleted_at__isnull=True,
    ).exclude(pk__in=kept if incomes else ())


def destroy_expired_resolutions(today=None) -> int:
    """Torna quantes resolucions ha destruït. La sol·licitud no canvia. Una que falla no atura les
    altres i es torna a provar l'endemà. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    destroyed = 0
    finished = GrantApplication.objects.filter(status__in=FINISHED)
    for application in finished.annotate(finished_at=Max("transitions__at")).order_by("pk"):
        if application.finished_at is None:
            continue
        incomes = list(application.incomes.select_related("movement__reversal"))
        dates = [day for income in incomes for day in income_dates(income)]
        if today <= limit_after(max([timezone.localdate(application.finished_at), *dates])):
            continue
        for file in _resolutions(application, incomes):
            try:
                with transaction.atomic():
                    # Bloquejada: desfer-ne el tancament o la denegació alhora s'espera.
                    if finished.select_for_update().filter(pk=application.pk).first() is None:
                        break
                    files.destroy(file, actor=RESOLUTION_ACTOR)
                destroyed += 1
            except Exception:
                logger.exception("Destrucció de la resolució %s", file.pk)
    return destroyed
