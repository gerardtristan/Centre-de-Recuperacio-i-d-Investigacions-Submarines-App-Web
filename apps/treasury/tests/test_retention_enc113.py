"""ENC-113 (P-1263 A, decisió 133; RN-M09-31): el motiu escrit en excloure una línia de l'extracte
es buida amb el concepte, a la línia i al registre d'activitat, amb el mateix termini i el mateix
interruptor. I el de desfer l'exclusió, que només és al registre (ENC-179; MAN-83, decisió 137).
El registre continua sent immutable per a tota la resta. Només dades inventades."""

from datetime import date, datetime, timedelta
from importlib import import_module

import pytest
from django.db import DatabaseError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.models import QuerySet
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core import audit
from apps.core.imports import bank_statement as bs
from apps.core.models import AuditEntry, ImportBatch
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses.tests.test_retention_enc052 import switched_on  # noqa: F401 (fixture)
from apps.treasury import reconciliation, retention
from apps.treasury.models import StatementLineState
from apps.treasury.tests.test_reconciliation import treasurer  # noqa: F401 (fixture)
from apps.treasury.tests.test_retention_enc101 import AFTER, LAST_DAY, NAME, S, concepts, confirmed
from conftest import CommittedDataTestCase

pytestmark = pytest.mark.django_db
GONE = audit.DESTROYED_REASON
WHY = "Ho va pagar l'Anna Prova Inventada"
UNDO_WHY = "Era el pagament de l'Anna Prova Inventada"


@pytest.fixture
def excluded(treasurer):  # noqa: F811
    """Un extracte del 2026 amb una línia exclosa dues vegades, una d'exclosa i conciliada després,
    i una de pendent que també va ser exclosa."""
    batch = confirmed(treasurer)
    lines = list(batch.lines.order_by("row"))
    for line in lines:
        reconciliation.exclude(line, reason=WHY, by=treasurer)
        reconciliation.undo_exclusion(line, reason=UNDO_WHY, by=treasurer)
    reconciliation.exclude(lines[0], reason=f"{WHY}, ara sí", by=treasurer)
    states = [StatementLineState.objects.get(statement_line=line) for line in lines]
    StatementLineState.objects.filter(pk=states[1].pk).update(
        status=S.RECONCILED, to_review=False, review_reason=""
    )
    touched(2026)
    return batch, states


def touched(year):
    moment = timezone.make_aware(datetime(year, 12, 1, 12))
    StatementLineState.objects.update(updated_at=moment)


def reasons(state, action=reconciliation.EXCLUDED):
    entries = AuditEntry.objects.filter(action=action, target_id=str(state.pk)).order_by("pk")
    return list(entries.values_list("reason", flat=True))


def test_switched_off_no_reason_is_touched(excluded, settings):
    assert settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED is False  # el valor de sempre
    before = list(AuditEntry.objects.order_by("pk").values())
    retention.destroy_expired_concepts(today=date(2099, 1, 1))
    assert list(AuditEntry.objects.order_by("pk").values()) == before
    excluded[1][0].refresh_from_db()
    assert excluded[1][0].exclusion_reason == f"{WHY}, ara sí"


def test_after_the_term_every_reason_of_a_closed_line_goes_and_nothing_else(
    excluded, switched_on, treasurer, login_as  # noqa: F811
):  # fmt: skip
    batch, (twice, once, still_open) = excluded
    before = list(AuditEntry.objects.order_by("pk").values())
    assert retention.destroy_expired_concepts(today=LAST_DAY) == 0
    assert list(AuditEntry.objects.order_by("pk").values()) == before

    assert retention.destroy_expired_concepts(today=AFTER) == 2
    twice.refresh_from_db()
    assert (twice.status, twice.exclusion_reason) == (S.EXCLUDED, GONE)
    assert twice.updated_at.year == 2026  # el dia de l'últim canvi no es toca
    assert reasons(twice) == [GONE, GONE] and reasons(once) == [GONE]
    for state in (twice, once):  # MAN-83: el motiu de desfer l'exclusió, també
        assert reasons(state, reconciliation.EXCLUSION_UNDONE) == [GONE]
    # La pendent encara es treballa: ni el concepte ni cap motiu.
    assert concepts(batch) == ["", "", NAME] and reasons(still_open) == [WHY]
    assert reasons(still_open, reconciliation.EXCLUSION_UNDONE) == [UNDO_WHY]
    after = list(AuditEntry.objects.filter(pk__lte=before[-1]["id"]).order_by("pk").values())
    assert [{**e, "reason": ""} for e in after] == [{**e, "reason": ""} for e in before]
    entry = AuditEntry.objects.get(action=retention.REASONS_DESTROYED)
    assert (entry.target_id, entry.details) == (
        str(batch.pk),
        {"retention_years": 6, "reasons": 5},
    )

    # Idempotent, i les pantalles que ho ensenyaven no fallen.
    count = AuditEntry.objects.count()
    assert retention.destroy_expired_concepts(today=AFTER) == 0
    assert AuditEntry.objects.count() == count
    client = login_as(treasurer, AREA_ADMIN)
    page = client.get(reverse("administration:treasury_reconciliation"), {"estat": "excluded"})
    assert page.status_code == 200 and "Anna" not in page.content.decode()


def test_a_line_without_a_concept_loses_the_reason_too(treasurer, switched_on):  # noqa: F811
    data = b"Data;Concepte;Import;Saldo\n02/11/2026;;45,00;145,00\n"
    line = confirmed(treasurer, data).lines.get()
    state = reconciliation.exclude(line, reason=WHY, by=treasurer)
    touched(2026)
    assert retention.destroy_expired_concepts(today=AFTER) == 0  # cap concepte per buidar
    state.refresh_from_db()
    assert state.exclusion_reason == GONE and reasons(state) == [GONE]


def test_an_undone_statement_counts_from_the_day_it_was_undone(
    excluded, switched_on, treasurer  # noqa: F811
):  # fmt: skip
    batch, states = excluded
    StatementLineState.objects.filter(pk=states[1].pk).update(status=S.PENDING)
    bs.undo(batch, by=treasurer, reason="Fitxer equivocat")
    undone = timezone.now() + timedelta(days=400)  # un altre any que la importació
    limit = date(timezone.localdate(undone).year + 7, 1, 1)
    ImportBatch.objects.filter(pk=batch.pk).update(undone_at=undone)
    retention.destroy_expired_concepts(today=limit - timedelta(days=1))
    assert reasons(states[1]) == [WHY]
    retention.destroy_expired_concepts(today=limit)
    assert [reasons(state) for state in states] == [[GONE, GONE], [GONE], [GONE]]
    assert [reasons(state, reconciliation.EXCLUSION_UNDONE) for state in states] == [[GONE]] * 3


def test_if_the_log_fails_the_line_keeps_everything(excluded, switched_on, monkeypatch, caplog):  # noqa: F811
    batch, (twice, *_rest) = excluded

    def broken(*args):
        raise DatabaseError("Prova")

    monkeypatch.setattr(audit, "destroy_exclusion_reasons", broken)
    assert retention.destroy_expired_concepts(today=AFTER) == 0
    twice.refresh_from_db()
    assert twice.exclusion_reason == f"{WHY}, ara sí" and concepts(batch) == [NAME] * 3
    assert f"extracte {batch.pk}" in caplog.text and "Anna" not in caplog.text


@pytest.mark.parametrize("action", [reconciliation.EXCLUDED, reconciliation.EXCLUSION_UNDONE])
def test_the_log_is_still_immutable_for_everything_else(excluded, action):
    batch, (twice, once, _open) = excluded
    line_entries = AuditEntry.objects.filter(target_id=str(once.pk)).order_by("pk")
    entry = line_entries.get(action=action)

    def refused(row, setting=audit._THIRD_PARTY_SETTING, **values):
        with pytest.raises(DatabaseError, match="no es pot modificar"), transaction.atomic():
            with audit.identity_substitution(setting):
                QuerySet(AuditEntry).filter(pk=row.pk).update(**values)

    refused(entry, reason=GONE)  # la línia encara té el concepte
    batch.lines.update(concept="")
    current = AuditEntry.objects.filter(target_id=str(twice.pk), action=action).first()
    refused(current, reason=GONE)  # l'estat de la línia encara porta el motiu
    for values in (
        {"reason": "Un altre text"},
        {"reason": ""},
        {"reason": GONE, "details": {}},
        {"reason": GONE, "actor_account": None},
        {"reason": GONE, "created_at": timezone.now()},
        {"reason": GONE, "old_value": "Anna"},
        {"reason": GONE, "new_value": "Anna"},
        {"reason": GONE, "field": "status"},
        {"reason": GONE, "action": "treasury.una_altra"},
    ):
        refused(entry, **values)
    refused(entry, setting=audit._SUBSTITUTION_SETTING, reason=GONE)
    # Una altra acció de la mateixa línia, també buida de concepte: el motiu no es toca.
    other = audit.record(reconciliation.CONFIRMED, target=once, reason=WHY, actor=retention.ACTOR)
    refused(other, reason=GONE)
    refused(AuditEntry.objects.exclude(target_type=entry.target_type).first(), reason=GONE)
    with pytest.raises(DatabaseError), transaction.atomic():
        QuerySet(AuditEntry).filter(pk=entry.pk).update(reason=GONE)  # sense el paràmetre
    for sql in ("DELETE FROM core_auditentry", "TRUNCATE core_auditentry CASCADE"):
        with pytest.raises(DatabaseError), transaction.atomic():
            with audit.identity_substitution(audit._THIRD_PARTY_SETTING):
                with connection.cursor() as cursor:
                    cursor.execute(sql)
    label = StatementLineState._meta.label_lower
    assert audit.destroy_exclusion_reasons(action, {label: [once.pk]}) == 1


def exclusion_function():
    with connection.cursor() as cursor:
        cursor.execute("SELECT prosrc FROM pg_proc WHERE proname = 'core_is_destroyed_exclusion'")
        return cursor.fetchone()[0]


def functions():
    """El codi del disparador del registre i si hi ha la funció de l'excepció nova."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT prosrc FROM pg_proc WHERE proname = 'core_auditentry_immutable'")
        source = cursor.fetchone()[0]
        cursor.execute("SELECT 1 FROM pg_proc WHERE proname = 'core_is_destroyed_exclusion'")
        return source, cursor.fetchone() is not None


class TestMigrationIsReversible(CommittedDataTestCase):
    def test_undoing_0129_leaves_the_trigger_of_0119(self):
        block = import_module(
            "apps.core.migrations.0129_destroyed_exclusion_reasons"
        ).EXCLUSION_BLOCK
        now, exists = functions()
        assert exists and now.count(block) == 1
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        try:
            MigrationExecutor(connection).migrate([("core", "0128_expired_concepts_and_reasons")])
            assert functions() == (now.replace(block, ""), False)
        finally:
            MigrationExecutor(connection).migrate(leaves)
        assert functions() == (now, True)

    def test_undoing_0141_leaves_the_exact_function_of_0129(self):
        original = import_module("apps.core.migrations.0129_destroyed_exclusion_reasons")
        before = import_module(
            "apps.core.migrations.0141_destroyed_undo_exclusion_reasons"
        ).Migration
        body = original.EXCLUSION_SQL.split("$$")[1]
        trigger, now = functions(), exclusion_function()
        assert now != body and now.count("treasury.") == body.count("treasury.") + 1
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        try:
            MigrationExecutor(connection).migrate(before.dependencies)
            assert (functions(), exclusion_function()) == (trigger, body)
        finally:
            MigrationExecutor(connection).migrate(leaves)
        assert (functions(), exclusion_function()) == (trigger, now)
