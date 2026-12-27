"""El nom i el NIF d'un proveïdor que és una persona, i els seus documents, passat el termini legal
(ENC-052; P-1075 A, decisió 130; ENC-064; P-1210, P-1211 i P-1232, decisió 131; RN-M09-31,
CA-M09-38, T-M09-29). També el pagador d'«Altres ingressos» (ENC-101; P-1235 A, decisió 132) i el
seu document (ENC-113; P-1264 A, decisió 133).

El termini és el dels altres registres econòmics (`core.locked_data_retention_years`, 6 anys) i
compta com allà: des del 31/12 de l'any de l'última despesa. Després, el nom i el NIF passen a ser
una referència («PROV-0007»), també al registre d'activitat, i el proveïdor queda inactiu. Els
documents de les seves despeses es destrueixen (`destroy_documents`). Els imports, les dates i els
números no canvien. Els clients d'una factura feta a mà: `apps/invoicing/retention.py`; els
paquets de justificació: `apps/grants/retention.py`; el concepte de l'extracte del banc:
`apps/treasury/retention.py`; el comprovant d'un pagament a mà: `apps/payments/retention.py`.

Que és una persona se sap pel format del document (`is_person`). Si no n'hi ha o no s'entén, no es
toca res i un avís a la safata de qui paga les despeses diu quants n'hi ha. S'espera si té una
despesa per pagar o si un altre mòdul encara en necessita la identitat (`register_hold`: un ajut
obert; quan es tanca o es denega, el termini compta des d'aquell dia, si és posterior a l'última
despesa). Una persona amb més d'una fitxa té un sol termini.

Apagat per defecte: no es pot desfer (`EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED`).
"""

import datetime
import logging
import re

from django.conf import settings
from django.db import transaction
from django.db.models import Max, Q
from django.utils import timezone
from django.utils.translation import ngettext

from apps.core import audit, files, locked_data
from apps.core.models import PrivateFile
from apps.core.normalization import normalize_document
from apps.members.forms import parse_document

from . import documents
from .catalogues import CATALOGUES
from .models import Expense, OtherIncome, Supplier
from .services import PAY

DESTROYED = "expenses.supplier_identity_destroyed"
PAYER_DESTROYED = "expenses.payer_destroyed"
ACTOR = audit.system("expenses.destroy_expired_identities")
_ENTITY = re.compile(r"^[A-HJNP-SUVW]\d{7}[0-9A-J]$")  # CIF d'una entitat
# NIF d'una persona sense DNI ni NIE: porta la lletra de control d'un DNI amb un zero al davant.
_KLM = re.compile(r"^[KLM](?=\d{7}[A-Z]$)")

logger = logging.getLogger(__name__)


def is_person(tax_id: str) -> bool | None:
    """Sí: un DNI, un NIE o un NIF K, L o M amb la lletra correcta. No: el CIF d'una entitat.
    `None`: no n'hi ha o no s'entén, i no es toca."""
    tax_id = normalize_document(tax_id)
    if parse_document(_KLM.sub("0", tax_id)):
        return True
    return False if _ENTITY.match(tax_id) else None


_HOLDS: list = []


def register_hold(check) -> None:
    """El crida un mòdul que encara pot necessitar la identitat d'un proveïdor. `check(expenses)`,
    amb les seves despeses, torna si s'ha d'esperar i, si no, el moment des d'on també compta el
    termini (o `None`)."""
    _HOLDS.append(check)


_INCOME_HOLDS: list = []


def register_income_hold(check) -> None:
    """Com `register_hold`, per al document d'uns «Altres ingressos»: `check(incomes)`."""
    _INCOME_HOLDS.append(check)


def limit_after(last: datetime.date) -> datetime.date:
    """Últim dia que es conserven, com a `locked_data`: el 31/12 de l'any de l'últim registre més el
    termini, que es llegeix a cada crida."""
    return datetime.date(last.year + locked_data.retention_years(), 12, 31)


def audit_details(ref, limit) -> dict:
    years = locked_data.retention_years()
    return {"reference": ref, "retention_years": years, "last_record_year": limit.year - years}


def _same_person(supplier) -> list[int]:
    """Les fitxes amb el mateix NIF, escrit com sigui. Sense NIF, només la seva."""
    tax_id = normalize_document(supplier.tax_id)
    if not tax_id:
        return [supplier.pk]
    every = Supplier.objects.values_list("pk", "tax_id")
    return [pk for pk, other in every if normalize_document(other) == tax_id]


def _held_limit(dates, checks, rows):
    """El termini des de l'última data, també la que digui un altre mòdul; `None` si s'espera."""
    dates = list(dates)
    for check in checks:
        wait, since = check(rows)
        if wait:
            return None
        if since is not None:
            dates.append(timezone.localdate(since))
    return limit_after(max(dates))


def _limit(expenses):
    """Últim dia que es conserven, o `None` si no n'hi ha cap o s'ha d'esperar."""
    if expenses.filter(status=Expense.Status.TO_PAY).exists():
        return None
    # `updated_at`: pagar-la o anul·lar-la anys després també compta.
    last = expenses.aggregate(invoiced=Max("invoice_date"), touched=Max("updated_at"))
    if last["invoiced"] is None:
        return None
    dates = [last["invoiced"], timezone.localdate(last["touched"])]
    return _held_limit(dates, _HOLDS, expenses)


def destroy_expired(today=None) -> int:
    """Torna de quants proveïdors s'ha substituït la identitat. Un que falla no atura els altres.
    Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    destroyed, unrecognised = 0, []
    for pk in list(Supplier.objects.order_by("pk").values_list("pk", flat=True)):
        try:
            with transaction.atomic():
                # Bloquejat: una despesa nova d'aquest proveïdor s'espera.
                supplier = Supplier.objects.select_for_update().get(pk=pk)
                person, ref = is_person(supplier.tax_id), supplier.reference
                if person is False or supplier.identity_destroyed:
                    continue
                limit = _limit(Expense.objects.filter(supplier__in=_same_person(supplier)))
                if limit is None or today <= limit:
                    continue
                if person is None:
                    unrecognised.append(pk)
                    continue
                supplier.name = supplier.tax_id = ref
                supplier.active = False
                supplier.save(update_fields=["name", "tax_id", "active"])
                audit.substitute_third_party(supplier, ref)
                details = audit_details(ref, limit)
                audit.record(DESTROYED, actor=ACTOR, target=supplier, details=details)
            destroyed += 1
        except Exception:
            logger.exception("Destrucció de la identitat del proveïdor %s", pk)
    if unrecognised:
        text = ngettext(
            "%(count)s proveïdor amb el termini de conservació vençut no té cap NIF que es "
            "reconegui. No s'hi ha tocat res: si és una persona, escriu-ne el NIF.",
            "%(count)s proveïdors amb el termini de conservació vençut no tenen cap NIF que es "
            "reconegui. No s'hi ha tocat res: si són persones, escriu-ne el NIF.",
            len(unrecognised),
        ) % {"count": len(unrecognised)}
        locked_data.notify_kept(
            PAY, text, actor=ACTOR, kind=Supplier, pks=unrecognised,
            view="administration:expense_catalogues", perm=CATALOGUES,
        )  # fmt: skip
    return destroyed


# --- El pagador (P-1235 A, decisió 132) i el document (P-1264 A, decisió 133) d'«Altres ingressos»


def _income_dates(income) -> list[datetime.date]:
    """Els dies de què compta el termini: l'ingrés i, si es va anul·lar, el contramoviment."""
    movement = income.movement
    dates = [movement.value_date, timezone.localdate(movement.recorded_at)]
    if movement.is_reversed:
        dates.append(timezone.localdate(movement.reversal.recorded_at))
    return dates


def destroy_payers(today=None) -> int:
    """El pagador passa a ser una referència («PAG-0007»); torna quants. Tots, també el d'una
    entitat: és un text lliure i no se sap si és una persona. El termini compta des de l'últim dels
    seus moviments: l'ingrés i, si es va anul·lar, el contramoviment. Un que falla no atura els
    altres. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    destroyed = 0
    for income in OtherIncome.objects.select_related("movement__reversal").order_by("pk"):
        if income.payer == income.reference:
            continue
        limit = limit_after(max(_income_dates(income)))
        if today <= limit:
            continue
        try:
            with transaction.atomic():
                income.payer = income.reference
                income.save(update_fields=["payer"])
                details = audit_details(income.reference, limit)
                audit.record(PAYER_DESTROYED, actor=ACTOR, target=income, details=details)
            destroyed += 1
        except Exception:
            logger.exception("Destrucció del pagador de l'ingrés %s", income.pk)
    return destroyed


def destroy_income_documents(today=None) -> int:
    """Destrueix el document (la resolució o el contracte); torna quants. El termini és el del
    pagador. El d'un ajut s'espera fins que la sol·licitud es tanca, com les seves despeses
    (P-1232 B), i el de més d'un ingrés, fins que venç l'últim. La fila de l'ingrés no canvia. Un
    que falla no atura els altres i es torna a provar l'endemà. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    destroyed = 0
    for file in PrivateFile.objects.filter(
        pk__in=OtherIncome.objects.values("document_file"), deleted_at__isnull=True
    ).order_by("pk"):
        try:
            incomes = OtherIncome.objects.filter(document_file=file)
            dates = [
                day
                for income in incomes.select_related("movement__reversal")
                for day in _income_dates(income)
            ]
            limit = _held_limit(dates, _INCOME_HOLDS, incomes)
            if limit is None or today <= limit:
                continue
            with transaction.atomic():
                files.destroy(file, actor=ACTOR)
            destroyed += 1
        except Exception:
            logger.exception("Destrucció del document d'un altre ingrés %s", file.pk)
    return destroyed


# --- Els documents que porten el nom (P-1211 A, decisió 131) ---------------------------------

_FILES = ("invoice_file", "invoice_masked_file", "payment_proof_file", "payment_proof_masked_file")


def documents_expired(expenses, today) -> bool:
    """Si ja es pot destruir un fitxer amb els documents d'aquestes despeses: hi surt una persona
    amb la identitat destruïda i a ningú més no li queda termini. D'una persona compten totes les
    seves despeses; d'una empresa, només aquestes. Un NIF que no s'entén atura."""
    suppliers = list(Supplier.objects.filter(expenses__in=expenses).distinct())
    if not any(supplier.identity_destroyed for supplier in suppliers):
        return False
    for supplier in suppliers:
        if supplier.identity_destroyed:
            limit = _limit(supplier.expenses.all())
        elif is_person(supplier.tax_id) is False:
            limit = _limit(expenses.filter(supplier=supplier))
        else:
            return False
        if limit is None or today <= limit:
            return False
    return True


def _files(expense):
    """Els fitxers d'una despesa que encara hi són: els vigents, els il·legibles i les còpies
    substituïdes, que cap camp ja no apunta (`documents` posa el número de la despesa al nom)."""
    ids = {getattr(expense, f"{name}_id") for name in _FILES} - {None}
    ids.update(expense.illegible_marks.values_list("file", flat=True))
    return PrivateFile.objects.filter(
        Q(pk__in=ids) | Q(download_name__contains=f"-despesa-{expense.pk}."),
        kind__in=documents.FILE_KINDS,
        deleted_at__isnull=True,
    )


def destroy_documents(today=None) -> int:
    """Destrueix les factures, els comprovants del banc i les còpies de les despeses d'un proveïdor
    amb la identitat ja destruïda; torna quants fitxers. La fila de la despesa no canvia. Un fitxer
    lligat també a la despesa d'algú altre s'espera; un que falla no atura els altres i es torna a
    provar l'endemà. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    destroyed = 0
    for expense in Expense.objects.filter(supplier__tax_id__startswith="PROV-").order_by("pk"):
        for file in _files(expense):
            try:
                uses = Q(pk=expense.pk) | Q(illegible_marks__file=file)
                for name in _FILES:
                    uses |= Q(**{name: file})
                if not documents_expired(Expense.objects.filter(uses).distinct(), today):
                    continue
                with transaction.atomic():
                    files.destroy(file, actor=ACTOR)
                destroyed += 1
            except Exception:
                logger.exception("Destrucció del document %s", file.pk)
    return destroyed
