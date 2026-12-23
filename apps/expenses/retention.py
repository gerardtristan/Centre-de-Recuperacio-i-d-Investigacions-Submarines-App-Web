"""El nom i el NIF d'un proveïdor que és una persona, passat el termini legal (ENC-052; P-1075 A,
decisió 130; ENC-064; P-1210 i P-1232, decisió 131; RN-M09-31, CA-M09-38, T-M09-29).

El termini és el dels altres registres econòmics (`core.locked_data_retention_years`, 6 anys) i
compta com allà: des del 31/12 de l'any de l'última despesa. Després, el nom i el NIF passen a ser
una referència («PROV-0007»), també al registre d'activitat, i el proveïdor queda inactiu. Els
imports, les dates i els números de les despeses no canvien. Els clients d'una factura feta a mà:
`apps/invoicing/retention.py`.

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
from django.db.models import Max
from django.utils import timezone
from django.utils.translation import ngettext

from apps.core import audit, locked_data
from apps.core.normalization import normalize_document
from apps.members.forms import parse_document

from .catalogues import CATALOGUES
from .models import Expense, Supplier
from .services import PAY

DESTROYED = "expenses.supplier_identity_destroyed"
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


def _limit(expenses):
    """Últim dia que es conserven, o `None` si no n'hi ha cap o s'ha d'esperar."""
    if expenses.filter(status=Expense.Status.TO_PAY).exists():
        return None
    # `updated_at`: pagar-la o anul·lar-la anys després també compta.
    last = expenses.aggregate(invoiced=Max("invoice_date"), touched=Max("updated_at"))
    if last["invoiced"] is None:
        return None
    dates = [last["invoiced"], timezone.localdate(last["touched"])]
    for check in _HOLDS:
        wait, since = check(expenses)
        if wait:
            return None
        if since is not None:
            dates.append(timezone.localdate(since))
    return limit_after(max(dates))


def destroy_expired(today=None) -> int:
    """Torna de quants proveïdors s'ha substituït la identitat. Un que falla no atura els altres.
    Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    destroyed = unrecognised = 0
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
                    unrecognised += 1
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
            unrecognised,
        ) % {"count": unrecognised}
        view = "administration:expense_catalogues"
        locked_data.notify_kept(PAY, text, view=view, perm=CATALOGUES)
    return destroyed
