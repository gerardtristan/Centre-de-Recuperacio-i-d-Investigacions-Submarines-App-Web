"""ENC-101 (P-1235 A, decisió 132; RN-M09-31): sis anys després, el concepte de les línies tancades
de l'extracte es buida i en queda una empremta amb clau, que serveix per no tornar-les a importar.
Apagat, no es toca res. Només dades inventades."""

import hashlib
from datetime import date, datetime, timedelta

import pytest
from django.conf import settings as django_settings
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from apps.core.imports import bank_statement as bs
from apps.core.models import AuditEntry, ImportBatch, ImportLine
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses.tests.test_retention_enc052 import switched_on  # noqa: F401 (fixture)
from apps.treasury import retention, tasks
from apps.treasury.models import StatementLineState
from apps.treasury.tests.test_reconciliation import treasurer  # noqa: F401 (fixture)
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
LAST_DAY, AFTER = date(2032, 12, 31), date(2033, 1, 1)  # d'una línia del 2026
NAME = "TRANSF ANNA PROVA INVENTADA"
ROWS = ("02/11/2026;%s;45,00;145,00", "03/11/2026;%s;-12,30;132,70", "04/11/2026;%s;7,00;139,70")
STATEMENT = "\n".join(["Data;Concepte;Import;Saldo", *(row % NAME for row in ROWS), ""]).encode()
S = StatementLineState.Status


def confirmed(by, data=STATEMENT):
    return bs.confirm(bs.preview(data, by=by)["token"], by=by)


def set_state(line, status, year=2026):
    StatementLineState.objects.filter(statement_line=line).update(
        status=status,
        exclusion_reason="Motiu inventat" if status == S.EXCLUDED else "",
        updated_at=timezone.make_aware(datetime(year, 12, 1, 12)),
    )


@pytest.fixture
def closed(treasurer):  # noqa: F811
    """Un extracte del 2026: una línia conciliada, una d'exclosa i una altra, l'última."""
    batch = confirmed(treasurer)
    lines = list(batch.lines.order_by("row"))
    for line, status in zip(lines, (S.RECONCILED, S.EXCLUDED, S.RECONCILED), strict=True):
        set_state(line, status)
    return batch, lines


def concepts(batch):
    return list(batch.lines.order_by("row").values_list("concept", flat=True))


def test_switched_off_changes_nothing(closed, settings):
    assert settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED is False  # el valor de sempre
    assert retention.destroy_expired_concepts(today=date(2099, 1, 1)) == 0
    assert concepts(closed[0]) == [NAME] * 3


def test_after_the_term_only_the_concept_goes(closed, switched_on, treasurer):  # noqa: F811
    batch, lines = closed
    kept = ("row", "result", "value_date", "amount_cents", "balance_cents")
    before = list(batch.lines.order_by("row").values(*kept))
    assert retention.destroy_expired_concepts(today=LAST_DAY) == 0
    assert retention.destroy_expired_concepts(today=AFTER) == 3
    assert concepts(batch) == [""] * 3
    assert list(batch.lines.order_by("row").values(*kept)) == before
    entry = AuditEntry.objects.get(action=bs.audit.Action.BANK_STATEMENT_CONCEPTS_DESTROYED)
    assert (entry.target_id, entry.details) == (str(batch.pk), {"lines": 3, "retention_years": 6})
    assert retention.destroy_expired_concepts(today=AFTER) == 0  # idempotent, sense cap més entrada
    page = client_for(treasurer).get(reverse("administration:treasury_reconciliation"), {"tot": 1})
    assert page.status_code == 200 and NAME not in page.content.decode()


@pytest.mark.parametrize("status", [S.PENDING, S.PROPOSED])
def test_an_open_line_is_never_touched(closed, switched_on, status):  # noqa: F811
    batch, lines = closed
    set_state(lines[1], status)
    assert retention.destroy_expired_concepts(today=date(2099, 1, 1)) == 2
    assert concepts(batch) == ["", NAME, ""]


def test_the_term_counts_from_the_last_change_of_the_line(closed, switched_on):  # noqa: F811
    batch, lines = closed
    set_state(lines[2], S.RECONCILED, year=2028)  # es va conciliar més tard
    assert retention.destroy_expired_concepts(today=AFTER) == 2
    assert concepts(batch) == ["", "", NAME]
    assert retention.destroy_expired_concepts(today=date(2035, 1, 1)) == 1


def test_an_undone_statement_counts_from_the_day_it_was_undone(treasurer, switched_on):  # noqa: F811
    batch = confirmed(treasurer)
    bs.undo(batch, by=treasurer, reason="Fitxer equivocat")
    undone = timezone.now() + timedelta(days=400)  # un altre any que la importació
    limit = date(timezone.localdate(undone).year + 7, 1, 1)
    ImportBatch.objects.filter(pk=batch.pk).update(undone_at=undone)
    assert retention.destroy_expired_concepts(today=limit - timedelta(days=1)) == 0
    assert retention.destroy_expired_concepts(today=limit) == 3
    assert concepts(batch) == [""] * 3


def test_an_old_statement_does_not_create_the_lines_again(closed, switched_on, treasurer, settings):  # noqa: F811
    batch, _lines = closed
    retention.destroy_expired_concepts(today=AFTER)
    with pytest.raises(bs.Rejected, match="nothing_to_import"):
        confirmed(treasurer)
    # Una línia que només canvia de concepte continua sent nova, també sense concepte.
    others = [ROWS[0] % "UN ALTRE CONCEPTE", ROWS[1] % "", ROWS[2] % NAME]
    data = "\n".join(["Data;Concepte;Import;Saldo", *others, ""]).encode()
    results = [line["result"] for line in bs.preview(data, by=treasurer)["lines"]]
    assert results == [bs.NEW, bs.NEW, bs.DUPLICATE]
    # Amb una clau nova, l'anterior encara val si s'ha deixat a la llista.
    settings.SECRET_KEY_FALLBACKS = [settings.SECRET_KEY]
    settings.SECRET_KEY = settings.SECRET_KEY[::-1]
    assert bs.preview(STATEMENT, by=treasurer)["counts"][bs.NEW] == 0
    assert ImportLine.objects.filter(batch__kind="bank_statement").count() == 3


def test_the_fingerprint_says_nothing_without_the_key(closed, switched_on):  # noqa: F811
    batch, lines = closed
    retention.destroy_expired_concepts(today=AFTER)
    prints = list(batch.lines.values_list("concept_fingerprint", flat=True))
    assert len(set(prints)) == 3  # el mateix text, tres empremtes: no lliga les línies entre elles
    line = lines[0]
    key = (line.value_date.isoformat(), line.amount_cents, NAME, line.balance_cents)
    plain = {hashlib.sha256(text.encode()).hexdigest() for text in (NAME, bs.json.dumps(key))}
    assert not plain & set(prints)
    assert bs._fingerprints(key)[0] in prints and django_settings.SECRET_KEY not in str(prints)


def test_the_database_refuses_the_concept_and_its_fingerprint_together(closed):
    with pytest.raises(IntegrityError), transaction.atomic():
        ImportLine.objects.filter(pk=closed[1][0].pk).update(concept_fingerprint="a" * 64)


def test_one_statement_that_fails_does_not_stop_the_others(
    closed, switched_on, treasurer, monkeypatch  # noqa: F811
):  # fmt: skip
    second = confirmed(treasurer, STATEMENT.replace(b"/11/", b"/10/"))
    for line in second.lines.all():
        set_state(line, S.EXCLUDED)
    real = bs.destroy_concepts

    def fails_first(batch, *args, **kwargs):
        done = real(batch, *args, **kwargs)
        if batch == closed[0]:
            raise RuntimeError
        return done

    monkeypatch.setattr(bs, "destroy_concepts", fails_first)
    assert retention.destroy_expired_concepts(today=AFTER) == 3
    assert concepts(closed[0]) == [NAME] * 3 and concepts(second) == [""] * 3


def test_the_daily_task_runs_it(monkeypatch):
    called = []
    monkeypatch.setattr(retention, "destroy_expired_concepts", lambda: called.append(1))
    tasks.destroy_expired_concepts(0)
    assert called == [1]
