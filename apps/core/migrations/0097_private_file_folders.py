"""P-900 (decisió 114; T-M00-16): els fitxers privats dels tipus que es desen dins d'una
transacció que encara són a l'arrel es mouen a la carpeta del seu tipus. Ara només n'hi ha de
proves. Res que no sigui un `PrivateFile` d'aquests tipus no es toca (mai les imatges de la web,
`MediaAsset`). Per a cada fitxer: còpia, comprovació byte a byte, la fila apunta a la còpia i
només llavors s'esborra l'original; si la còpia o la comprovació fallen, l'original i la fila es
queden com eren. El registre d'activitat guarda només quants n'ha mogut (i quants han fallat)."""

from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.db import migrations

# Còpia de `files.KIND_PREFIXES` en aquest moment (els comprovants ja hi eren des de la P-12c).
FOLDERS = {
    "expense_invoice": "despeses/",
    "expense_bank_proof": "despeses/",
    "expense_masked_copy": "despeses/",
    "certification_photo": "titulacions/",
    "environment_photo": "fotos-entorn/",
    "issued_invoice": "factures/",
}


def _read(storage, key):
    with storage.open(key, "rb") as handle:
        return handle.read()


def move(apps, schema_editor):
    PrivateFile = apps.get_model("core", "PrivateFile")
    AuditEntry = apps.get_model("core", "AuditEntry")
    storage = storages["private"]
    moved = failed = 0
    at_root = PrivateFile.objects.filter(kind__in=FOLDERS, deleted_at__isnull=True).exclude(
        storage_key__contains="/"
    )
    for file in at_root:
        old = file.storage_key
        copy = None
        try:
            content = _read(storage, old)
            copy = storage.save(FOLDERS[file.kind] + old, ContentFile(content))
            if _read(storage, copy) != content:
                raise OSError("La còpia no és idèntica.")
        except Exception:
            if copy:
                storage.delete(copy)
            failed += 1
            continue
        file.storage_key = copy
        file.save(update_fields=["storage_key"])
        # P-890 (D2, per defecte): «no esborra res» vol dir cap fitxer perdut; l'original de
        # l'arrel s'esborra només quan la fila ja apunta a una còpia comprovada.
        storage.delete(old)
        moved += 1
    # Sense res a moure (una base de dades nova), cap entrada.
    if moved or failed:
        AuditEntry.objects.create(
            actor_kind="system",
            actor_origin="core.0097_private_file_folders",
            action="files.moved",
            details={"count": moved, **({"failed": failed} if failed else {})},
        )


class Migration(migrations.Migration):
    # Cada fitxer es confirma tot sol: si la migració s'atura a mig camí, cap fila no torna a
    # apuntar a un original que ja s'ha esborrat.
    atomic = False

    dependencies = [("core", "0096_people_search_per_hour_permission")]

    operations = [migrations.RunPython(move, migrations.RunPython.noop)]
