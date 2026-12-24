"""ENC-113 (P-1264 A, decisió 133; RN-M09-31): el comprovant d'un pagament a mà es destrueix quan
venç el termini legal de qui paga. El pagament es queda. Apagat, no es toca res. Només dades i
fitxers inventats."""

from datetime import date, datetime

import pytest
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.core import audit
from apps.core.models import AuditEntry, Charge, Payment, PrivateFile
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses.tests.test_retention_enc052 import switched_on  # noqa: F401 (fixture)
from apps.payments import retention, tasks
from apps.treasury import services as treasury
from apps.treasury.tests.test_manual_payment import cash, fee, treasurer  # noqa: F401 (fixtures)
from apps.treasury.tests.test_manual_payment_proof import PDF
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
YEAR = timezone.localdate().year
LAST_DAY, AFTER = date(YEAR + 6, 12, 31), date(YEAR + 7, 1, 1)


@pytest.fixture
def payment(fee, treasurer, cash):  # noqa: F811
    treasury.record_manual_payment(
        fee.charge, account=cash, reason="En efectiu (inventat)", by=treasurer,
        proof=SimpleUploadedFile("rebut.pdf", PDF),
    )  # fmt: skip
    return Payment.objects.select_related("proof").get()


def is_stored(proof):
    proof.refresh_from_db()
    return proof.deleted_at is None and storages["private"].exists(proof.storage_key)


def test_switched_off_the_proof_stays(payment, settings):
    assert settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED is False  # el valor de sempre
    assert retention.destroy_proofs(today=date(2099, 1, 1)) == 0
    assert is_stored(payment.proof)


def test_after_the_term_only_the_proof_goes(payment, switched_on, treasurer):  # noqa: F811
    before = Payment.objects.values().get()
    browser, url = client_for(treasurer), reverse("administration:treasury_movements")
    link = reverse("administration:private_file", args=[payment.proof.pk])
    assert retention.destroy_proofs(today=LAST_DAY) == 0 and is_stored(payment.proof)
    page = browser.get(url).content.decode()
    assert link in page and "Document destruït" not in page

    assert retention.destroy_proofs(today=AFTER) == 1 and not is_stored(payment.proof)
    assert Payment.objects.values().get() == before  # també que hi havia un comprovant
    entry = AuditEntry.objects.get(action=audit.Action.FILE_DELETED)
    assert (entry.actor_origin, entry.target_id) == (
        retention.PROOFS_ORIGIN,
        str(payment.proof.pk),
    )
    page = browser.get(url).content.decode()
    assert "Document destruït" in page and link not in page
    assert browser.get(link).status_code == 404
    assert retention.destroy_proofs(today=AFTER) == 0  # idempotent


def test_a_later_record_of_the_same_person_starts_the_term_again(payment, switched_on):  # noqa: F811
    """Com les factures d'un proveïdor: compta l'últim registre econòmic de la persona."""
    later = Charge.objects.create(
        person=payment.charge.person, kind=Charge.Kind.FEE, concept="Quota inventada",
        amount_cents=4500, department=payment.charge.department,
    )  # fmt: skip
    moment = timezone.make_aware(datetime(YEAR + 2, 6, 1, 12))
    Charge.objects.filter(pk=later.pk).update(created_at=moment, updated_at=moment)
    assert retention.destroy_proofs(today=date(YEAR + 8, 12, 31)) == 0
    assert retention.destroy_proofs(today=date(YEAR + 9, 1, 1)) == 1


def test_if_the_storage_fails_the_proof_is_tried_again(payment, switched_on, monkeypatch, caplog):  # noqa: F811
    storage, real = storages["private"], storages["private"].delete

    def broken(name):
        raise OSError("Prova")

    monkeypatch.setattr(storage, "delete", broken)
    assert retention.destroy_proofs(today=AFTER) == 0 and is_stored(payment.proof)
    assert not AuditEntry.objects.filter(action=audit.Action.FILE_DELETED).exists()
    assert f"pagament {payment.pk}" in caplog.text
    monkeypatch.setattr(storage, "delete", real)
    assert retention.destroy_proofs(today=AFTER) == 1
    assert PrivateFile.objects.filter(pk=payment.proof.pk).exists()  # la fila es queda


def test_the_daily_task_runs_it(monkeypatch):
    called = []
    monkeypatch.setattr(retention, "destroy_proofs", lambda: called.append(1))
    tasks.destroy_expired_proofs(0)
    assert called == [1]
