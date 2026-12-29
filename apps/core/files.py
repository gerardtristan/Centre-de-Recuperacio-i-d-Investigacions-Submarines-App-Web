"""Fitxers privats, versió mínima (spec 00, annex B; decisions 005, 010 i 035; V-08).

- El contingut és a l'emmagatzematge «private» (`STORAGES`): Scaleway Object Storage a París a
  producció, amb l'API S3 estàndard; fora de producció, `LocalSignedStorage`, que l'imita en
  una carpeta local. Cap compte de Scaleway fora de producció.
- Només s'hi arriba amb una URL signada de curta durada (`PRIVATE_FILES_SIGNED_URL_TTL`,
  5 minuts), que es genera després de comprovar el compte i l'objecte (`can_access`). Sense
  permís, «no trobat».
- Els tipus d'`ENCRYPTED_KINDS` (documents de justificació de la 051, factures emeses, fotos de
  titulacions de la 104, fotos de les sortides de medi ambient, la resolució d'un ajut, documents
  de llicències i fitxers dels comentaris d'una activitat; T-M09-25a, T-M02-20, T-M09A-20b, ENC-134
  i ENC-146) es xifren a l'aplicació
  abans de desar-los, amb la clau pròpia `FILE_ENCRYPTION_KEYS`. No tenen mai URL signada: només
  surten desxifrats per la vista `private_file`, amb `open_decrypted`, que comprova `can_access` i
  deixa cada obertura al registre d'activitat. Els documents de justificació no els torna a obrir
  qui els ha pujat: només els comptes d'administrador amb el permís (RN-M09-23). Els de llicències
  no surten per aquí, sinó per la vista del 06, que hi posa la marca d'aigua (RN-M06-29).
- Clau i identificador aleatoris: cap nom previsible, cap dada personal a la ruta.
- Els fitxers pujats es comproven pel contingut i per la mida (`validate_upload`; checklist C10).
  Els de Word, PowerPoint, Excel i LibreOffice només entren si qui crida els demana a `allowed`, i
  s'obren per comprovar-los (`office_files`; ENC-146).
- L'exportació RGPD caduca als `GDPR_EXPORT_RETENTION_DAYS` dies i la tasca diària l'esborra.
- Cada tipus que es desa dins d'una transacció va a la seva carpeta (`KIND_PREFIXES`: comprovants,
  despeses, titulacions, fotos de l'entorn, documents de recerca, comentaris…); si la
  transacció es desfà després de desar-ne un, la tasca diària n'esborra el fitxer sense fila
  (`purge_orphan_files`; P-12c, P-900).
- En un esborrat RGPD, els fitxers de la persona sense obligació legal s'esborren (RN-B8):
  `expire_owner_files`: l'exportació RGPD, les fotos de titulacions i els documents de llicències.
  Un tipus amb obligació
  legal (factures, justificants) no ha d'entrar a `ERASABLE_KINDS`: es bloqueja amb el seu mòdul.

Fora d'abast ara: els fitxers de cada mòdul (carnet en PDF a la T-M01-19) i les còpies (RN-B6).
"""

import codecs
import datetime
import io
import logging
import time
import uuid
from pathlib import Path

from django.conf import settings
from django.core import signing
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, storages
from django.db import transaction
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext

from . import audit, crypto, office_files
from .models import PrivateFile
from .permissions import has_perm

# V-08: tipus permesos als fitxers pujats; el CSV, només a les importacions.
UPLOAD_TYPES = frozenset({"application/pdf", "image/jpeg", "image/png", "image/webp", "image/heic"})
IMPORT_TYPES = frozenset({"text/csv"})
# L'extracte bancari també pot ser un fitxer de text Norma 43 (T-M00-09).
BANK_STATEMENT_TYPES = frozenset({"text/csv", "text/plain"})
# El fitxer de retornats del banc és XML (pain.002; T-M05b-12b).
BANK_RETURNS_TYPES = frozenset({"application/xml"})
# Els formats que es poden admetre als comentaris d'una activitat (ENC-146); els actius són l'ajust
# `activities.comment_file_types` (VC-87). Sense HEIC: res no en sap treure la ubicació (P-1304 A).
ACTIVITY_FILE_TYPES = (
    (UPLOAD_TYPES - {"image/heic"}) | office_files.TYPES | {"text/plain", "text/csv"}
)

_EXTENSIONS = {
    "application/pdf": {".pdf"},
    "image/jpeg": {".jpg", ".jpeg"},
    "image/png": {".png"},
    "image/webp": {".webp"},
    "image/heic": {".heic", ".heif"},
    "text/csv": {".csv"},
    "text/plain": {".n43", ".txt"},
    "application/xml": {".xml"},
    **office_files.EXTENSIONS,
}
_HEIC_BRANDS = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1"}

# Permís que deixa obrir un fitxer d'una altra persona, segons el tipus (RN-B4).
_KIND_PERMISSION = {
    PrivateFile.Kind.GDPR_EXPORT: "core.gdpr.handle",
    PrivateFile.Kind.PAYMENT_PROOF: "core.charges.record_manual",  # M14 (P-12b; P-405)
    # 051 (RN-M09-23): només el tresorer i la junta, permisos protegits.
    PrivateFile.Kind.EXPENSE_INVOICE: "expenses.documents.open",  # C5
    PrivateFile.Kind.EXPENSE_BANK_PROOF: "expenses.documents.open",
    PrivateFile.Kind.EXPENSE_MASKED_COPY: "expenses.documents.open",
    PrivateFile.Kind.GRANT_PACKAGE: "grants.documents.open",  # AJ12
    # P-1040 A (D2, la més prudent): com els documents de justificació, sense l'administrador.
    PrivateFile.Kind.GRANT_RESOLUTION: "grants.documents.open",  # AJ12
    PrivateFile.Kind.ISSUED_INVOICE: "expenses.invoices.issue",  # MG9; el client, amb el personal
    PrivateFile.Kind.CERTIFICATION_PHOTO: "activities.card_photos.view",  # AC24 (RN-M02-48)
    PrivateFile.Kind.ENVIRONMENT_PHOTO: "activities.environment.manage",  # AC14 (T-M02-20; P-41)
    PrivateFile.Kind.RESEARCH_DOCUMENT: "activities.environment.manage",  # AC14 (P-545, RN-M02-60)
    # LC12 (RN-M06-29). El 06 hi registra una condició: només s'obre per la seva vista.
    PrivateFile.Kind.LICENCE_DOCUMENT: "licences.documents",
    PrivateFile.Kind.ACTIVITY_FILE: "activities.environment.manage",  # AC14 (ENC-146)
}
# Un altre permís que també val. Qui gestiona l'activitat comenta al fil (ENC-146); quines
# activitats són les seves ho diu la comprovació que hi registra el mòdul (`register_access_check`).
_KIND_ALTERNATIVE_PERMISSION = {PrivateFile.Kind.ACTIVITY_FILE: "activities.manage"}  # AC7

# Xifrats a l'aplicació abans de desar-los (051 i 104): mai URL signada.
ENCRYPTED_KINDS = frozenset(
    {
        PrivateFile.Kind.EXPENSE_INVOICE,
        PrivateFile.Kind.EXPENSE_BANK_PROOF,
        PrivateFile.Kind.EXPENSE_MASKED_COPY,
        PrivateFile.Kind.ISSUED_INVOICE,
        PrivateFile.Kind.GRANT_PACKAGE,
        PrivateFile.Kind.GRANT_RESOLUTION,
        PrivateFile.Kind.CERTIFICATION_PHOTO,
        PrivateFile.Kind.ENVIRONMENT_PHOTO,
        PrivateFile.Kind.RESEARCH_DOCUMENT,
        PrivateFile.Kind.LICENCE_DOCUMENT,
        PrivateFile.Kind.ACTIVITY_FILE,
    }
)
# Sempre com a descàrrega, també les imatges: mai dins de la pàgina (ENC-146).
DOWNLOAD_ONLY_KINDS = frozenset({PrivateFile.Kind.ACTIVITY_FILE})
# No s'obren fins que un mòdul hi registra la pantalla (`register_access_check`): el permís del
# tipus no diu si el compte veu aquell comentari (ENC-146).
_CHECK_REQUIRED_KINDS = frozenset({PrivateFile.Kind.ACTIVITY_FILE})
# El titular (qui l'ha pujat) no el torna a obrir amb el compte personal (RN-M09-23).
_ADMIN_ONLY_KINDS = frozenset(
    {
        PrivateFile.Kind.EXPENSE_INVOICE,
        PrivateFile.Kind.EXPENSE_BANK_PROOF,
        PrivateFile.Kind.EXPENSE_MASKED_COPY,
        PrivateFile.Kind.GRANT_PACKAGE,
        PrivateFile.Kind.GRANT_RESOLUTION,
        # La foto d'una sortida és del club: el propietari és qui l'ha pujat, que no l'obre amb
        # el compte personal (T-M02-20; P-41).
        PrivateFile.Kind.ENVIRONMENT_PHOTO,
        PrivateFile.Kind.RESEARCH_DOCUMENT,  # també és del club (P-545)
        PrivateFile.Kind.ACTIVITY_FILE,  # i el fitxer d'un comentari (ENC-146)
    }
)

_LOCAL_SALT = "apps.core.files.local"

logger = logging.getLogger(__name__)

# P-12c i P-900 (decisió 114): carpeta pròpia de cada tipus que es desa dins d'una transacció
# (un format, no un valor de negoci). La neteja dels orfes només mira dins d'aquestes carpetes: a
# l'arrel hi ha fitxers d'altres mòduls sense `PrivateFile` (p. ex. les imatges de la web).
PROOF_PREFIX = "comprovants/"
KIND_PREFIXES = {
    PrivateFile.Kind.PAYMENT_PROOF: PROOF_PREFIX,
    PrivateFile.Kind.EXPENSE_INVOICE: "despeses/",
    PrivateFile.Kind.EXPENSE_BANK_PROOF: "despeses/",
    PrivateFile.Kind.EXPENSE_MASKED_COPY: "despeses/",
    PrivateFile.Kind.CERTIFICATION_PHOTO: "titulacions/",
    PrivateFile.Kind.ENVIRONMENT_PHOTO: "fotos-entorn/",
    PrivateFile.Kind.RESEARCH_DOCUMENT: "recerca/",
    PrivateFile.Kind.ISSUED_INVOICE: "factures/",
    PrivateFile.Kind.GRANT_RESOLUTION: "ajuts/",
    PrivateFile.Kind.LICENCE_DOCUMENT: "llicencies/",
    PrivateFile.Kind.ACTIVITY_FILE: "comentaris/",
}
# Marge tècnic d'integritat, no de negoci: mai no es toca un fitxer d'una pujada en curs.
ORPHAN_MIN_AGE = datetime.timedelta(hours=24)


def _local_signer() -> signing.Signer:
    # «~» i no el «:» per defecte: a la ruta, el servidor de proves en viu de Windows llegeix
    # «X:» com una unitat de disc (T-M01-22). La caducitat va dins del contingut signat.
    return signing.Signer(salt=_LOCAL_SALT, sep="~")


class LinkRejected(Exception):
    """Enllaç local caducat, manipulat o d'un fitxer que ja no hi és."""


def _detect(head: bytes) -> str | None:
    """Tipus real pels primers bytes, no per l'extensió (RN-B3)."""
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head[4:8] == b"ftyp" and head[8:12] in _HEIC_BRANDS:
        return "image/heic"
    return None


def _looks_like_text(head: bytes) -> bool:
    if b"\x00" in head:
        return False
    try:
        # Sense `final`: el tall dels primers 64 KB pot caure al mig d'una lletra amb accent.
        codecs.getincrementaldecoder("utf-8")().decode(head)
    except UnicodeDecodeError:
        return False
    return True


def types_of(extensions) -> frozenset:
    """Els tipus d'unes extensions sense punt («docx»), com les desa l'ajust VC-87."""
    return frozenset(
        kind for kind, names in _EXTENSIONS.items() if any(f".{e}" in names for e in extensions)
    )


def validate_upload(uploaded, *, allowed=UPLOAD_TYPES, bank_statement=False) -> str:
    """Comprova la mida i el tipus d'un fitxer pujat i en torna el tipus real.

    El tipus surt del contingut i l'extensió hi ha de correspondre (CA-B1, CA-B2). Si `allowed` té
    algun document d'`office_files`, el paquet s'obre i l'error diu per què es rebutja. D'un
    d'aquests documents (el tipus és a `office_files.TYPES`), `store` en desa sempre la còpia que en
    fa `office_files.clean_copy`, mai l'original: només porta el que s'ha comprovat.

    `bank_statement`: només la pantalla de l'extracte del banc, que admet el `.n43`.
    """
    if uploaded.size > settings.UPLOAD_MAX_BYTES:
        raise ValidationError(
            gettext("El fitxer supera la mida màxima de %(mb)s MB.")
            % {"mb": settings.UPLOAD_MAX_BYTES // (1024 * 1024)},
            code="too_large",
        )
    if uploaded.size == 0:
        raise ValidationError(gettext("El fitxer és buit."), code="empty")

    uploaded.seek(0)
    head = uploaded.read(64 * 1024)
    uploaded.seek(0)
    detected = _detect(head)
    extension = Path(uploaded.name or "").suffix.lower()
    office_allowed = not office_files.TYPES.isdisjoint(allowed)
    if office_allowed:
        office_files.check_not_old_or_protected(head)
        if head.startswith(office_files.ZIP_MAGIC):
            detected = office_files.package_type(uploaded, uploaded.size)
            uploaded.seek(0)
    if detected is None and _looks_like_text(head):
        if head.removeprefix(b"\xef\xbb\xbf").lstrip().startswith(b"<"):
            detected = "application/xml"
        else:
            detected = "text/plain" if extension in _EXTENSIONS["text/plain"] else "text/csv"

    names = {name for kind in allowed for name in _EXTENSIONS[kind]}
    if not bank_statement:
        names.discard(".n43")  # és text, però només del banc
    if detected not in allowed or extension not in _EXTENSIONS[detected] & names:
        message = gettext("Aquest tipus de fitxer no és permès.")
        if office_allowed and detected == "image/heic":
            message = gettext(
                "Les fotos HEIC no s'admeten aquí. Desa-la com a JPG, o fes-ne una captura de "
                "pantalla, i torna-la a pujar."
            )
        elif office_allowed and extension in names:
            if detected is None and extension in {".csv", ".txt"}:
                message = gettext(
                    "No es pot llegir el text d'aquest fitxer. Torna'l a desar amb la codificació "
                    "UTF-8 (a l'Excel, «CSV UTF-8») i puja'l un altre cop."
                )
            else:
                message = gettext(
                    "El contingut d'aquest fitxer no és el que diu el nom (%(extension)s). Obre'l "
                    "amb el programa amb què el vas fer, torna'l a desar i puja'l un altre cop."
                ) % {"extension": extension}
        raise ValidationError(message, code="type")
    return detected


def store(
    content: bytes, *, owner, kind: str, content_type: str, download_name: str
) -> PrivateFile:
    """Desa un fitxer (generat per la plataforma o ja validat amb `validate_upload`) i el
    registra. Els tipus d'`ENCRYPTED_KINDS` es xifren abans d'arribar a l'emmagatzematge.
    `owner=None` només per al PDF d'una factura a una empresa, que és del club (T-M09-32): cap
    compte personal no l'obre, només MG9."""
    if kind == PrivateFile.Kind.ACTIVITY_FILE and content_type in office_files.TYPES:
        content = office_files.clean_copy(io.BytesIO(content), len(content))
    key = KIND_PREFIXES.get(kind, "") + uuid.uuid4().hex
    expires_at = None
    if kind == PrivateFile.Kind.GDPR_EXPORT:
        expires_at = timezone.now() + datetime.timedelta(days=settings.GDPR_EXPORT_RETENTION_DAYS)
    storage = storages["private"]
    stored = crypto.encrypt_bytes(content) if kind in ENCRYPTED_KINDS else content
    saved = storage.save(key, ContentFile(stored))
    try:
        return PrivateFile.objects.create(
            storage_key=saved,
            kind=kind,
            owner=owner,
            content_type=content_type,
            size_bytes=len(content),
            download_name=download_name,
            expires_at=expires_at,
        )
    except Exception:
        storage.delete(saved)
        raise


# Condicions que un mòdul afegeix a un tipus de fitxer (p. ex. un interruptor de configuració):
# si en torna fals, ningú no l'obre. El nucli no importa cap mòdul (T-M02-43).
_ACCESS_GUARDS: dict[str, object] = {}


def register_access_guard(kind: str, guard) -> None:
    """El crida un mòdul al seu `AppConfig.ready`: `guard(file)` decideix si el tipus s'obre."""
    _ACCESS_GUARDS[kind] = guard


# On es veu cada tipus, amb el compte que l'obre (C5, ENC-032): si algun mòdul hi registra una
# pantalla, el permís del tipus no és prou i cal que alguna d'aquestes comprovacions sigui certa.
_ACCESS_CHECKS: dict[str, list] = {}


def register_access_check(kind: str, check) -> None:
    """El crida un mòdul al seu `AppConfig.ready`: `check(account, file)` diu si el compte veu
    l'objecte del fitxer a la pantalla del mòdul."""
    _ACCESS_CHECKS.setdefault(kind, []).append(check)


def can_access(account, file: PrivateFile) -> bool:
    """El compte pot obrir el fitxer? El titular, amb el seu compte personal; un compte
    d'administrador, només amb el permís del tipus de fitxer (rol i objecte) i, si n'hi ha, alguna
    de les comprovacions de `register_access_check`. Abans de tot, la condició que el mòdul hagi
    registrat per al tipus (`register_access_guard`)."""
    from apps.accounts.models import Account

    if file.deleted_at is not None or (file.expires_at and file.expires_at <= timezone.now()):
        return False
    guard = _ACCESS_GUARDS.get(file.kind)
    if guard is not None and not guard(file):
        return False
    if not isinstance(account, Account) or not account.is_active:
        return False
    if account.kind == Account.Kind.PERSONAL:
        return (
            file.owner_id is not None  # un fitxer del club (T-M09-32) no és de cap persona
            and account.person_id == file.owner_id
            and file.kind not in _ADMIN_ONLY_KINDS
        )
    alternative = _KIND_ALTERNATIVE_PERMISSION.get(file.kind)
    if not has_perm(account, _KIND_PERMISSION[file.kind], file.owner) and not (
        alternative and has_perm(account, alternative, file.owner)
    ):
        return False
    checks = _ACCESS_CHECKS.get(file.kind)
    if not checks:
        return file.kind not in _CHECK_REQUIRED_KINDS
    return any(check(account, file) for check in checks)


def signed_url(account, file: PrivateFile, *, request=None) -> str:
    """URL signada de curta durada, només si el compte hi té accés; si no, «no trobat».

    El registre d'activitat guarda qui l'ha demanada i de quin fitxer; mai la URL (RN-52).
    Els fitxers xifrats no en tenen mai: es llegeixen amb `open_decrypted`.
    """
    if file.kind in ENCRYPTED_KINDS:
        raise ValueError("Un fitxer xifrat no té URL signada: open_decrypted (T-M09-25a).")
    if not can_access(account, file):
        raise Http404
    audit.record(
        audit.Action.FILE_URL_ISSUED,
        actor=account,
        target=file,
        details={"kind": file.kind},
        request=request,
    )
    return storages["private"].url(
        file.storage_key,
        parameters={
            "ResponseContentDisposition": f'attachment; filename="{file.download_name}"',
            "ResponseContentType": file.content_type,
        },
        expire=settings.PRIVATE_FILES_SIGNED_URL_TTL,
    )


def open_decrypted(account, file: PrivateFile, *, request=None) -> bytes:
    """Contingut desxifrat d'un fitxer d'`ENCRYPTED_KINDS`, només si el compte hi té accés (si
    no, «no trobat» i no es desxifra res). Cada obertura queda al registre d'activitat (051;
    RN-M02-48)."""
    if file.kind not in ENCRYPTED_KINDS:
        raise ValueError("Només per a fitxers xifrats; els altres, signed_url.")
    if not can_access(account, file):
        raise Http404
    audit.record(
        audit.Action.FILE_OPENED,
        actor=account,
        target=file,
        details={"kind": file.kind},
        request=request,
    )
    return read_decrypted(file)


def read_decrypted(file: PrivateFile) -> bytes:
    """Només per als serveis que ja han comprovat el permís i deixat el registre."""
    with storages["private"].open(file.storage_key, "rb") as handle:
        return crypto.decrypt_bytes(handle.read())


# Els únics tipus que un mòdul pot fer públics: les fotos de les sortides que el 02 dona com a
# publicables (RN-M02-23, RP-M07-02; T-M07-30). Mai carnets, avatars, justificants ni factures.
PUBLISHABLE_KINDS = frozenset({PrivateFile.Kind.ENVIRONMENT_PHOTO})


def open_published(file: PrivateFile) -> bytes:
    """Contingut desxifrat d'un fitxer que el seu mòdul acaba de tornar a comprovar com a
    publicable, per a la web pública (sense compte). La condició del tipus (`register_access_guard`)
    i la caducitat valen igual; sense registre per visita (no hi ha cap persona que l'obri)."""
    if file.kind not in PUBLISHABLE_KINDS:
        raise ValueError("Aquest tipus de fitxer no es pot publicar.")
    guard = _ACCESS_GUARDS.get(file.kind)
    expired = file.expires_at and file.expires_at <= timezone.now()
    if file.deleted_at is not None or expired or (guard is not None and not guard(file)):
        raise Http404
    return read_decrypted(file)


def purge_expired() -> int:
    """Esborra els fitxers caducats (V-08: exportació RGPD als 7 dies). Torna quants."""
    now = timezone.now()
    storage = storages["private"]
    expired = PrivateFile.objects.filter(expires_at__lte=now, deleted_at__isnull=True)
    count = 0
    for file in expired:
        storage.delete(file.storage_key)
        file.deleted_at = now
        file.save(update_fields=["deleted_at"])
        audit.record(
            audit.Action.FILE_DELETED,
            actor=audit.system("files.purge_expired"),
            target=file,
            details={"kind": file.kind},
        )
        count += 1
    return count


def purge_orphan_files(now=None) -> int:
    """P-12c i P-900: a cada carpeta de `KIND_PREFIXES`, esborra els fitxers sense cap
    `PrivateFile` (la transacció que els havia de registrar es va desfer) i amb més
    d'`ORPHAN_MIN_AGE`. Mai l'arrel. Torna quants. Si una carpeta no es pot llistar, ho apunta al
    registre del servidor, no n'esborra res i continua amb les altres."""
    now = now or timezone.now()
    storage = storages["private"]
    total = 0
    for prefix in sorted(set(KIND_PREFIXES.values())):
        try:
            names = storage.listdir(prefix)[1]
        except FileNotFoundError:  # encara cap fitxer en aquesta carpeta (emmagatzematge local)
            continue
        except Exception:
            logger.warning("No s'ha pogut llistar la carpeta %s per netejar els orfes.", prefix)
            continue
        keys = {prefix + name for name in names}
        keys -= set(
            PrivateFile.objects.filter(storage_key__in=keys).values_list("storage_key", flat=True)
        )
        count = 0
        for key in sorted(keys):
            if storage.get_modified_time(key) <= now - ORPHAN_MIN_AGE:
                storage.delete(key)
                count += 1
        if count:
            audit.record(
                audit.Action.FILE_DELETED,
                actor=audit.system("files.purge_orphan_files"),
                details={"folder": prefix, "count": count},
            )
        total += count
    return total


def delete_now(file: PrivateFile, *, actor, request=None) -> None:
    """Esborra un fitxer quan algú ho demana (p. ex. el titular d'una foto, RN-M02-49): des d'ara
    ningú no l'obre (`deleted_at`) i el contingut s'esborra en confirmar-se la transacció. Queda al
    registre d'activitat amb qui l'ha esborrat. No s'ha de fer servir per a documents amb
    obligació legal de conservació."""
    file.deleted_at = timezone.now()
    file.save(update_fields=["deleted_at"])
    key = file.storage_key
    transaction.on_commit(lambda: storages["private"].delete(key), robust=True)
    audit.record(
        audit.Action.FILE_DELETED,
        actor=actor,
        target=file,
        details={"kind": file.kind},
        request=request,
    )


def destroy(file: PrivateFile, *, actor) -> None:
    """Com `delete_now`, per a un document amb el termini legal de conservació vençut: el contingut
    s'esborra dins de la transacció. Si l'emmagatzematge falla, es desfà tot i es torna a provar
    l'endemà: cap fitxer no queda com a destruït amb el contingut encara desat."""
    delete_now(file, actor=actor)
    storages["private"].delete(file.storage_key)


# Tipus de fitxer sense obligació legal de conservació (RN-B8). Les fotos de titulacions
# s'esborren al moment en un esborrat RGPD (RN-M02-54); els documents de llicències, també
# (RN-M06-29).
ERASABLE_KINDS = frozenset(
    {
        PrivateFile.Kind.GDPR_EXPORT,
        PrivateFile.Kind.CERTIFICATION_PHOTO,
        PrivateFile.Kind.LICENCE_DOCUMENT,
    }
)


def expire_owner_files(owner, *, kinds=ERASABLE_KINDS) -> int:
    """Deixa caducats ara mateix els fitxers vius de la persona (RN-B8; i l'exportació anterior
    quan se'n demana una de nova): des d'aquest moment ningú no els pot obrir (`can_access`).
    El contingut s'esborra en confirmar-se la transacció; si aquell esborrat falla, el torna a
    provar la tasca diària (`purge_expired`). Així, si la transacció es desfà, no es perd cap
    fitxer. Torna quants n'ha caducat."""
    count = PrivateFile.objects.filter(owner=owner, kind__in=kinds, deleted_at__isnull=True).update(
        expires_at=timezone.now()
    )
    if count:
        transaction.on_commit(purge_expired, robust=True)
    return count


class LocalSignedStorage(FileSystemStorage):
    """Emmagatzematge local que imita Scaleway fora de producció (decisió 010).

    Les URL que dona porten la clau i la caducitat signades amb la clau de Django: com les de
    S3, són la credencial i, passat el termini, es rebutgen. No s'admet a producció.
    """

    def __init__(self, **kwargs):
        if not settings.PRIVATE_FILES_LOCAL_ALLOWED:
            raise ImproperlyConfigured(
                "L'emmagatzematge local de fitxers privats no s'admet en aquest entorn."
            )
        super().__init__(**kwargs)

    def url(self, name, parameters=None, expire=None, http_method=None):
        ttl = expire or settings.PRIVATE_FILES_SIGNED_URL_TTL
        token = _local_signer().sign_object({"k": name, "e": int(time.time()) + ttl})
        return reverse("core:local_private_file", args=[token])


def open_local(token: str) -> tuple[PrivateFile, object]:
    """Obre el fitxer d'un enllaç local signat, o aixeca `LinkRejected`."""
    try:
        payload = _local_signer().unsign_object(token)
    except signing.BadSignature:
        raise LinkRejected from None
    if not isinstance(payload, dict) or payload.get("e", 0) < time.time():
        raise LinkRejected
    file = PrivateFile.objects.filter(storage_key=payload.get("k"), deleted_at__isnull=True).first()
    if file is None:
        raise LinkRejected
    return file, storages["private"].open(file.storage_key, "rb")
