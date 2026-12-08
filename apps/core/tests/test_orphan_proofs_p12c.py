"""P-12c: neteja dels comprovants que han quedat sense pagament. Només dades inventades."""

import datetime

import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.utils import timezone

from apps.core import charges, files, tasks
from apps.core.audit import Action
from apps.core.models import AuditEntry, PrivateFile
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.treasury.tests.test_manual_payment import fee, treasurer  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.7\n%rebut inventat\n"
LATER = datetime.timedelta(hours=25)


@pytest.fixture(autouse=True)
def private_storage(settings, tmp_path):
    """Una carpeta buida per prova: els comptes no depenen de les altres proves."""
    settings.STORAGES = {
        **settings.STORAGES,
        "private": {
            "BACKEND": "apps.core.files.LocalSignedStorage",
            "OPTIONS": {"location": tmp_path},
        },
    }
    return storages["private"]


def _orphan(storage, name="0" * 32):
    return storage.save(files.PROOF_PREFIX + name, ContentFile(PDF))


def test_an_old_orphan_is_deleted_and_logged_with_the_count_only(private_storage):
    key = _orphan(private_storage)
    assert files.purge_orphan_proofs(timezone.now() + LATER) == 1
    assert not private_storage.exists(key)
    entry = AuditEntry.objects.get(action=Action.FILE_DELETED)
    assert entry.actor_origin == "files.purge_orphan_proofs"
    assert entry.details == {"kind": "payment_proof", "count": 1}
    assert not entry.target_id


def test_a_recent_orphan_is_kept(private_storage):
    """Una pujada amb la transacció encara oberta no es toca mai."""
    key = _orphan(private_storage)
    assert files.purge_orphan_proofs(timezone.now() + datetime.timedelta(hours=23)) == 0
    assert private_storage.exists(key)
    assert not AuditEntry.objects.filter(action=Action.FILE_DELETED).exists()


def test_a_proof_with_its_row_is_kept(private_storage, make_person):
    proof = files.store(PDF, owner=make_person("Anna", "Puig"), kind=PrivateFile.Kind.PAYMENT_PROOF,
                        content_type="application/pdf", download_name="c.pdf")  # fmt: skip
    assert proof.storage_key.startswith(files.PROOF_PREFIX)
    assert files.purge_orphan_proofs(timezone.now() + LATER) == 0
    assert private_storage.exists(proof.storage_key)


def test_objects_outside_the_proofs_folder_are_never_touched(private_storage):
    """A l'arrel hi ha fitxers d'altres mòduls sense `PrivateFile` (p. ex. `MediaAsset`)."""
    root = private_storage.save("1" * 32, ContentFile(PDF))
    other = private_storage.save("altres/" + "2" * 32, ContentFile(PDF))
    assert files.purge_orphan_proofs(timezone.now() + LATER) == 0
    assert private_storage.exists(root) and private_storage.exists(other)


def test_an_undone_manual_payment_leaves_an_orphan_that_the_daily_task_removes(
    private_storage,
    fee,  # noqa: F811
    treasurer,  # noqa: F811
):
    with pytest.raises(RuntimeError), transaction.atomic():
        charges.record_manual_payment(fee.charge, reason="Efectiu a la seu", by=treasurer,
                                      proof=SimpleUploadedFile("rebut.pdf", PDF))  # fmt: skip
        raise RuntimeError("compte d'ingrés no vàlid")
    assert not PrivateFile.objects.exists()
    [name] = private_storage.listdir(files.PROOF_PREFIX)[1]
    assert files.purge_orphan_proofs() == 0  # encara dins del marge
    assert files.purge_orphan_proofs(timezone.now() + LATER) == 1
    assert not private_storage.exists(files.PROOF_PREFIX + name)


def test_without_any_proof_yet_nothing_happens():
    assert files.purge_orphan_proofs() == 0


def test_a_listing_failure_does_not_stop_the_daily_task(private_storage, monkeypatch, caplog):
    key = _orphan(private_storage)

    def broken(path):
        raise OSError("emmagatzematge no disponible")

    monkeypatch.setattr(type(private_storage), "listdir", lambda self, path: broken(path))
    purged = []
    monkeypatch.setattr(files, "purge_expired", lambda: purged.append(1) or 0)
    tasks.purge_expired_files(timestamp=0)
    assert purged == [1]
    assert private_storage.exists(key)
    assert "No s'han pogut llistar" in caplog.text
