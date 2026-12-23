"""ENC-064 (P-1210 A, decisió 131; RN-M09-31): amb la identitat del proveïdor també se'n van el nom
i el NIF del registre d'activitat, que continua sent immutable per a tota la resta. Només dades
inventades."""

from datetime import date, datetime

import pytest
from django.db import DatabaseError, connection, transaction
from django.db.models import QuerySet
from django.utils import timezone

from apps.core import audit
from apps.core.models import AuditEntry
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses import catalogues, retention, services
from apps.expenses.models import Expense, Supplier
from apps.expenses.tests.test_expenses import data, treasurer  # noqa: F401 (fixture)
from apps.expenses.tests.test_retention_enc052 import switched_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
DNI, NIE = "00000000T", "X0000000T"
AFTER = date(2033, 1, 1)


def close(expense, year=2026):
    """Anul·lada i sense tocar des d'aquell any."""
    touched = timezone.make_aware(datetime(year, 11, 1, 12))
    Expense.objects.filter(pk=expense.pk).update(status="annulled", updated_at=touched)


# --- El registre d'activitat (P-1210 A) ----------------------------------------------------------


def test_p1210_the_name_and_the_tax_id_leave_the_log_and_the_rest_stays(treasurer, switched_on):  # noqa: F811
    anna, other = (
        catalogues.create(Supplier, by=treasurer, name="Anna Porva", tax_id=tax_id)
        for tax_id in (DNI, NIE)
    )
    for supplier in (anna, other):
        catalogues.update(supplier, by=treasurer, name="Anna Prova", tax_id=supplier.tax_id)
    close(services.record_expense(by=treasurer, **data(anna)))
    before = list(AuditEntry.objects.order_by("pk").values())
    assert retention.destroy_expired(today=AFTER) == 1

    ref = anna.reference
    after = list(AuditEntry.objects.filter(pk__lte=before[-1]["id"]).order_by("pk").values())
    created, changed = (
        next(e for e in after if e["action"] == action and e["target_id"] == str(anna.pk))
        for action in ("expenses.supplier_created", "expenses.supplier_changed")
    )
    assert created["details"] == {"name": ref, "tax_id": ref}
    assert (changed["field"], changed["old_value"], changed["new_value"]) == ("name", ref, ref)
    for old, new in zip(before, after, strict=True):
        if new["id"] in (created["id"], changed["id"]):  # l'acció, la data i l'actor es queden
            old, new = (
                {k: v for k, v in e.items() if k not in ("old_value", "new_value", "details")}
                for e in (old, new)
            )
        assert old == new


def test_the_log_is_still_immutable_for_everything_else(treasurer):  # noqa: F811
    """Amb el paràmetre posat, només hi entra la referència de la fitxa, i només al nom i al NIF."""
    anna = catalogues.create(Supplier, by=treasurer, name="Anna Porva", tax_id=DNI)
    catalogues.update(anna, by=treasurer, name="Anna Prova", tax_id=DNI)
    other = catalogues.create(Supplier, by=treasurer, name="Pau Prova", tax_id=NIE)
    category = catalogues.create(catalogues.ExpenseCategory, by=treasurer, name="Inventada")
    ref = anna.reference

    def entry(target, action="created"):
        return AuditEntry.objects.get(target_id=str(target.pk), action__endswith=f"_{action}",
                                      target_type=target._meta.label_lower)  # fmt: skip

    def refused(row, setting=audit._THIRD_PARTY_SETTING, **values):
        with pytest.raises(DatabaseError, match="no es pot modificar"), transaction.atomic():
            with audit.identity_substitution(setting):
                QuerySet(AuditEntry).filter(pk=row.pk).update(**values)

    created, changed = entry(anna), entry(anna, "changed")
    substituted = {"name": ref, "tax_id": ref}
    refused(created, details=substituted)  # la fitxa encara porta el nom
    Supplier.objects.filter(pk=anna.pk).update(name=ref, tax_id=ref)
    for values in (
        {"details": {"name": "Un altre nom", "tax_id": ref}},
        {"details": {"name": other.reference, "tax_id": ref}},
        {"details": {**substituted, "nota": ref}},
        {"details": {"tax_id": ref}},
        {"details": substituted, "reason": ref},
        {"details": substituted, "action": "expenses.altra"},
        {"details": substituted, "created_at": timezone.now()},
        {"details": substituted, "actor_account": None},
        {"old_value": ref},  # no hi havia cap valor
    ):
        refused(created, **values)
    refused(changed, old_value="Un altre nom")
    refused(changed, new_value=None)
    refused(changed, field="tax_id")
    refused(entry(other), details=substituted)
    refused(entry(category), details={"name": ref})
    refused(created, setting=audit._SUBSTITUTION_SETTING, details=substituted)
    with pytest.raises(DatabaseError), transaction.atomic():
        QuerySet(AuditEntry).filter(pk=created.pk).update(details=substituted)  # sense paràmetre
    for sql in ("DELETE FROM core_auditentry", "TRUNCATE core_auditentry CASCADE"):
        with pytest.raises(DatabaseError), transaction.atomic():
            with audit.identity_substitution(audit._THIRD_PARTY_SETTING):
                with connection.cursor() as cursor:
                    cursor.execute(sql)
    assert audit.substitute_third_party(anna, ref) == 2
