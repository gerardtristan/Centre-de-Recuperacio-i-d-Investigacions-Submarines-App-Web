"""El nom i el NIF d'un proveïdor que és una persona, passat el termini legal (ENC-052; P-1075 A,
decisió 130; RN-M09-31, CA-M09-38, T-M09-29).

El termini és el dels altres registres econòmics (`core.locked_data_retention_years`, 6 anys) i
compta com allà: des del 31/12 de l'any de l'última despesa. Després, el nom i el NIF passen a ser
una referència («PROV-0007») i el proveïdor queda inactiu. Els imports, les dates i els números de
les despeses no canvien. Els clients d'una factura feta a mà: `apps/invoicing/retention.py`.

Que és una persona se sap pel format del document (`is_person`). Si no n'hi ha o no s'entén, no es
toca res i un avís a la safata de qui paga les despeses diu quants n'hi ha.

Apagat per defecte: no es pot desfer (`EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED`).
"""

import datetime
import re

from django.conf import settings
from django.db import transaction
from django.db.models import Max
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.core import audit, locked_data, notices
from apps.core.normalization import normalize_document
from apps.core.permissions import accounts_with_perm, has_perm
from apps.members.forms import parse_document

from .catalogues import CATALOGUES
from .models import Expense, Supplier
from .services import PAY

DESTROYED = "expenses.supplier_identity_destroyed"
ACTOR = audit.system("expenses.destroy_expired_identities")
_ENTITY = re.compile(r"^[A-HJNP-SUVW]\d{7}[0-9A-J]$")  # CIF d'una entitat


def is_person(tax_id: str) -> bool | None:
    """Sí: un DNI o un NIE amb la lletra correcta. No: el CIF d'una entitat. `None`: no n'hi ha o no
    s'entén, i no es toca."""
    if parse_document(tax_id):
        return True
    return False if _ENTITY.match(normalize_document(tax_id)) else None


def reference(supplier) -> str:
    return f"PROV-{supplier.pk:04d}"


def limit_after(last: datetime.date) -> datetime.date:
    """Últim dia que es conserven, com a `locked_data`: el 31/12 de l'any de l'últim registre més el
    termini, que es llegeix a cada crida."""
    return datetime.date(last.year + locked_data.retention_years(), 12, 31)


def audit_details(ref, limit) -> dict:
    years = locked_data.retention_years()
    return {"reference": ref, "retention_years": years, "last_record_year": limit.year - years}


def notify_unrecognised(text: str, *, view: str = "", perm: str = "") -> None:
    """Un avís a la safata de qui paga les despeses (MG2). El mateix text no es repeteix cada dia:
    en surt un de nou quan canvia el nombre. Cap nom ni cap NIF."""
    title = _("Dades antigues que cal mirar")
    for account in accounts_with_perm(PAY, write=True):
        if notices.for_account(account).filter(title=title, text=text).exists():
            continue
        url = reverse(view) if view and has_perm(account, perm) else ""
        notices.create(account, title, text, url=url)


def _limit(supplier):
    """Últim dia que es conserven, o `None` si no té cap despesa o en té una per pagar."""
    expenses = Expense.objects.filter(supplier=supplier)
    if expenses.filter(status=Expense.Status.TO_PAY).exists():
        return None
    # `updated_at`: pagar-la o anul·lar-la anys després també compta.
    last = expenses.aggregate(invoiced=Max("invoice_date"), touched=Max("updated_at"))
    if last["invoiced"] is None:
        return None
    return limit_after(max(last["invoiced"], timezone.localdate(last["touched"])))


def destroy_expired(today=None) -> int:
    """Torna de quants proveïdors s'ha substituït la identitat. Idempotent."""
    if not settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    destroyed = unrecognised = 0
    for pk in list(Supplier.objects.order_by("pk").values_list("pk", flat=True)):
        with transaction.atomic():
            # Bloquejat: una despesa nova d'aquest proveïdor s'espera.
            supplier = Supplier.objects.select_for_update().get(pk=pk)
            ref = reference(supplier)
            person = is_person(supplier.tax_id)
            if person is False or supplier.tax_id == ref:
                continue
            limit = _limit(supplier)
            if limit is None or today <= limit:
                continue
            if person is None:
                unrecognised += 1
                continue
            supplier.name = supplier.tax_id = ref
            supplier.active = False
            supplier.save(update_fields=["name", "tax_id", "active"])
            audit.record(DESTROYED, actor=ACTOR, target=supplier, details=audit_details(ref, limit))
        destroyed += 1
    if unrecognised:
        text = ngettext(
            "%(count)s proveïdor amb el termini de conservació vençut no té cap NIF que es "
            "reconegui. No s'hi ha tocat res: si és una persona, escriu-ne el NIF.",
            "%(count)s proveïdors amb el termini de conservació vençut no tenen cap NIF que es "
            "reconegui. No s'hi ha tocat res: si són persones, escriu-ne el NIF.",
            unrecognised,
        ) % {"count": unrecognised}
        notify_unrecognised(text, view="administration:expense_catalogues", perm=CATALOGUES)
    return destroyed
