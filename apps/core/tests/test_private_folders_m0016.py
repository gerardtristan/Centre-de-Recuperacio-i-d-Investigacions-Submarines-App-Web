"""P-900 (decisió 114; T-M00-16): una carpeta pròpia per a cada tipus que es desa dins d'una
transacció, la neteja dels orfes a cada carpeta i la migració dels fitxers de l'arrel. Mai no es
toca cap imatge de la web (`MediaAsset`). Només dades inventades."""

import datetime
import importlib

import pytest
from django.apps import apps as django_apps
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.utils import timezone

from apps.core import crypto, files
from apps.core.models import AuditEntry, PrivateFile, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import media
from apps.website.tests.test_media_07 import PNG

pytestmark = pytest.mark.django_db
K = PrivateFile.Kind
PDF = b"%PDF-1.7\n%document inventat\n"
LATER = datetime.timedelta(hours=25)
FOLDERS = {
    K.EXPENSE_INVOICE: "despeses/",
    K.EXPENSE_BANK_PROOF: "despeses/",
    K.EXPENSE_MASKED_COPY: "despeses/",
    K.CERTIFICATION_PHOTO: "titulacions/",
    K.ENVIRONMENT_PHOTO: "fotos-entorn/",
    K.ISSUED_INVOICE: "factures/",
}
migration = importlib.import_module("apps.core.migrations.0097_private_file_folders")


@pytest.fixture(autouse=True)
def private_storage(settings, tmp_path):
    settings.STORAGES = {
        **settings.STORAGES,
        "private": {
            "BACKEND": "apps.core.files.LocalSignedStorage",
            "OPTIONS": {"location": tmp_path},
        },
    }
    return storages["private"]


@pytest.fixture
def web_image(make_admin):  # noqa: F811
    asset = media.store_image(PNG, actor=make_admin(Role.Code.ADMINISTRATOR),
                              alt_text="Una barca", shows_people=False)  # fmt: skip
    return [asset.storage_key, *asset.renditions.values()]


def _store(person, kind):
    return files.store(PDF, owner=person, kind=kind, content_type="application/pdf",
                       download_name="d.pdf")  # fmt: skip


def _at_root(storage, person, kind):
    """Un fitxer desat com abans de la P-900: a l'arrel."""
    content = crypto.encrypt_bytes(PDF) if kind in files.ENCRYPTED_KINDS else PDF
    key = storage.save(f"{PrivateFile.objects.count():032d}", ContentFile(content))
    return PrivateFile.objects.create(
        storage_key=key, kind=kind, owner=person, size_bytes=len(PDF),
        content_type="application/pdf", download_name="d.pdf",
    )  # fmt: skip


def test_the_folders_are_the_ones_in_the_migration():
    # Els documents de recerca (P-545) i les resolucions d'ajuts neixen amb la seva carpeta: cap
    # fitxer a l'arrel per moure.
    born_in_folder = {K.PAYMENT_PROOF, K.RESEARCH_DOCUMENT, K.GRANT_RESOLUTION, K.LICENCE_DOCUMENT,
                      K.ACTIVITY_FILE}  # fmt: skip
    assert {k: v for k, v in files.KIND_PREFIXES.items() if k not in born_in_folder} == FOLDERS
    assert migration.FOLDERS == FOLDERS


@pytest.mark.parametrize("kind", list(FOLDERS))
def test_a_new_file_goes_to_the_folder_of_its_kind(kind, make_person):
    file = _store(make_person("Anna", "Puig"), kind)
    assert file.storage_key.startswith(FOLDERS[kind])


@pytest.mark.parametrize("kind", [K.GDPR_EXPORT, K.GRANT_PACKAGE])
def test_out_of_scope_kinds_stay_at_the_root(kind, make_person):
    assert "/" not in _store(make_person("Anna", "Puig"), kind).storage_key


def test_the_purge_cleans_every_folder_and_never_the_root(private_storage, web_image, make_person):
    kept = _store(make_person("Anna", "Puig"), K.ISSUED_INVOICE).storage_key
    orphans = [private_storage.save(p + "0" * 32, ContentFile(PDF)) for p in set(FOLDERS.values())]
    root = private_storage.save("1" * 32, ContentFile(PDF))
    assert files.purge_orphan_files(timezone.now() + datetime.timedelta(hours=23)) == 0
    assert files.purge_orphan_files(timezone.now() + LATER) == len(orphans)
    assert not any(private_storage.exists(key) for key in orphans)
    assert all(private_storage.exists(key) for key in [kept, root, *web_image])
    folders = AuditEntry.objects.filter(action="files.deleted").values_list("details", flat=True)
    assert sorted(d["folder"] for d in folders) == sorted(set(FOLDERS.values()))


def test_a_listing_failure_in_one_folder_does_not_stop_the_others(private_storage, monkeypatch):
    orphan = private_storage.save("factures/" + "0" * 32, ContentFile(PDF))
    listdir = type(private_storage).listdir

    def broken(self, path):
        if path == "despeses/":
            raise OSError("emmagatzematge no disponible")
        return listdir(self, path)

    monkeypatch.setattr(type(private_storage), "listdir", broken)
    assert files.purge_orphan_files(timezone.now() + LATER) == 1
    assert not private_storage.exists(orphan)


def test_the_migration_moves_root_files_and_keeps_them_readable(
    private_storage, web_image, make_person
):
    person = make_person("Anna", "Puig")
    moved = [_at_root(private_storage, person, kind) for kind in FOLDERS]
    other = _at_root(private_storage, person, K.GDPR_EXPORT)
    loose = private_storage.save("2" * 32, ContentFile(PDF))
    old_keys = [file.storage_key for file in moved]
    migration.move(django_apps, None)
    for file, old in zip(moved, old_keys, strict=True):
        file.refresh_from_db()
        assert file.storage_key == FOLDERS[file.kind] + old
        assert not private_storage.exists(old)
        with private_storage.open(file.storage_key, "rb") as handle:
            assert crypto.decrypt_bytes(handle.read()) == PDF
    other.refresh_from_db()
    assert "/" not in other.storage_key and private_storage.exists(other.storage_key)
    assert all(private_storage.exists(key) for key in [loose, *web_image])
    entry = AuditEntry.objects.get(action="files.moved")
    assert entry.details == {"count": len(FOLDERS)}
    assert (entry.actor_kind, entry.target_id) == ("system", "")


def test_a_failed_copy_leaves_the_original_and_the_row_as_they_were(
    private_storage, monkeypatch, make_person
):
    file = _at_root(private_storage, make_person("Anna", "Puig"), K.CERTIFICATION_PHOTO)
    key = file.storage_key
    save = type(private_storage).save

    def bad_copy(self, name, content, max_length=None):
        return save(self, name, ContentFile(b"malmesa"), max_length)

    monkeypatch.setattr(type(private_storage), "save", bad_copy)
    migration.move(django_apps, None)
    file.refresh_from_db()
    assert file.storage_key == key and private_storage.exists(key)
    assert private_storage.listdir("titulacions/")[1] == []  # la còpia dolenta no es queda
    assert AuditEntry.objects.get(action="files.moved").details == {"count": 0, "failed": 1}


def test_with_nothing_to_move_there_is_no_audit_entry():
    migration.move(django_apps, None)
    assert not AuditEntry.objects.filter(action="files.moved").exists()
