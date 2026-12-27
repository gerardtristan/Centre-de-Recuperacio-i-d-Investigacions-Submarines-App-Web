"""Dades bloquejades i la seva consulta (T-M00-04; M13 `core.locked_data.view`, protegit; decisió
028, punt 2; 058, punt 7; spec 00, CA-19.3 i RN-91).

**Què és «bloquejat».** Quan s'anonimitza una persona (`privacy.anonymise_person`), els seus
registres econòmics (càrrecs, pagaments i quotes) no s'esborren ni es modifiquen. La identitat que
hi surt, però, la llei obliga a conservar-la fins al termini legal: abans de buidar-la de la
persona, `lock` en desa una còpia xifrada a `LockedIdentity`. Només si la persona té algun
càrrec: sense registres econòmics, no es conserva res.

**Quins camps** (`FIELDS`): nom, cognoms i document, el mínim per identificar qui va pagar
(decisió 115). Cap correu, telèfon, adreça ni data de naixement.

**Consulta (RN-91).** `consult` només amb M13 (tresorer i administrador, protegit: no s'edita des
de la matriu) i amb un motiu. Cada consulta queda al registre d'activitat amb el motiu i sense cap
valor. No hi ha cap altra lectura: ni llistat, ni cerca, ni exportació, ni la fitxa.

**Fitxers bloquejats (P-1045 B, decisió 128).** El PDF d'una factura porta el nom i el document. El
d'una persona esborrada l'obre només `open_file`, amb M13 i un motiu; cada obertura queda al
registre. La vista de fitxers de sempre (MG9, sense motiu) no l'obre.

**Termini (CA-19.5, RN-90; decisions 085, G-1, i 115).** Les dades bloquejades es destrueixen quan
han passat els anys de l'ajust `core.locked_data_retention_years` (6, de 6 a 10; AJ00-1, només
l'Administrador) des del 31/12 de l'any de l'últim registre econòmic de la persona, sigui del mòdul
que sigui: també una anul·lació, una devolució o un contramoviment d'un cobrament antic (vegeu
`register_records`). Els registres econòmics no s'esborren mai: queden lligats a la referència,
sense cap dada personal (058, punt 7). Ho fa cada dia la tasca
`core.destroy_expired_locked_data`, amb una entrada al registre.

**El PDF d'una factura (ENC-041; P-1074)** porta el nom i el document i no es pot anonimitzar. Quan
venç el mateix termini, `destroy_expired_files` el destrueix i la factura es queda amb el número,
els imports i les dates. Només amb `EXPIRED_INVOICE_PDFS_DESTROY_ENABLED` encès: apagat, el PDF
continua desat i ja no l'obre ningú.

**Els motius escrits a mà dels registres econòmics (ENC-101; P-1234 C)** es queden mentre dura el
termini i després passen a ser la referència: `privacy.destroy_expired_reasons`.

Base del termini (decisió 115, definitiva; el club no té gestoria): 6 anys de conservació de la
documentació comptable (Codi de comerç, article 30), que cobreix els 4 anys de prescripció
tributària (Llei general tributària, article 66), i el bloqueig «només pel termini de prescripció»
de la LOPDGDD (article 32). El mínim de l'ajust és el legal: no es pot posar menys. El màxim, 10:
si el club registra mai donatius de 100 € o més, la Llei 10/2010 (articles 25 i 39) en demana 10.
"""

import datetime
import json
import logging

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from . import audit, business_settings, charges, crypto, files, notices
from .models import AuditEntry, Charge, LockedIdentity, Payment, Person, PrivateFile
from .permissions import accounts_with_perm, has_perm

PERMISSION = "core.locked_data.view"  # M13
LOCKED = "locked_data.locked"
VIEWED = "locked_data.viewed"
DESTROYED = "locked_data.destroyed"
KEPT_NOTICE = "locked_data.kept_notified"
DESTROY_ORIGIN = "core.destroy_expired_locked_data"
RETENTION_YEARS = "core.locked_data_retention_years"
# El mínim que identifica qui va pagar (decisió 115; Q-14).
FIELDS = ("first_name", "last_name", "id_document_type", "id_document_number")
# Els fitxers de la persona que es conserven bloquejats (P-1045).
FILE_KINDS = (PrivateFile.Kind.ISSUED_INVOICE,)

logger = logging.getLogger(__name__)


def lock(person: Person) -> LockedIdentity | None:
    """Desa la identitat de la persona, xifrada, si té registres econòmics. Es crida dins de
    l'anonimització, abans de buidar la persona. Torna `None` si no hi ha res a conservar."""
    if not Charge.objects.filter(person=person).exists():
        return None
    payload = {name: getattr(person, name) for name in FIELDS}
    locked, _created = LockedIdentity.objects.update_or_create(
        person=person, defaults={"payload_encrypted": crypto.encrypt(json.dumps(payload))}
    )
    return locked


def record_locked(person: Person, *, by, request=None) -> None:
    """L'entrada del registre: quins camps s'han bloquejat, mai quins valors."""
    audit.record(LOCKED, actor=by, target=person, details={"fields": list(FIELDS)}, request=request)


def locked_people():
    """Les persones amb dades bloquejades: només la referència i la data."""
    return (
        LockedIdentity.objects.filter(person__status=Person.Status.ANONYMISED)
        .select_related("person")
        .order_by("-locked_at", "-pk")
    )


def can_consult(account, *, permissions=None) -> bool:
    return has_perm(account, PERMISSION, permissions=permissions)


def _require(by, reason) -> str:
    """M13 i un motiu; torna el motiu net."""
    if not can_consult(by):
        raise PermissionDenied
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Escriu el motiu de la consulta."))
    return reason


def _files(locked: LockedIdentity):
    return PrivateFile.objects.filter(
        owner=locked.person_id, kind__in=FILE_KINDS, deleted_at__isnull=True
    ).order_by("created_at", "pk")


def open_file(
    locked: LockedIdentity, file_id, *, by, reason: str, request=None
) -> tuple[PrivateFile, bytes]:
    """Un fitxer bloquejat de la persona, desxifrat (P-1045). Sense M13, `PermissionDenied`; sense
    motiu, `ValidationError`; si no és d'aquesta persona, «no trobat»."""
    reason = _require(by, reason)
    file = get_object_or_404(_files(locked), pk=file_id)
    audit.record(
        audit.Action.FILE_OPENED,
        actor=by,
        target=file,
        reason=reason,
        details={"kind": file.kind, "ref": locked.person.anonymous_ref},
        request=request,
    )
    return file, files.read_decrypted(file)


def consult(locked: LockedIdentity, *, by, reason: str, request=None) -> dict:
    """Torna la identitat, els registres econòmics i la llista de fitxers bloquejats. Sense M13,
    `PermissionDenied`; sense motiu, `ValidationError`. Cada consulta queda al registre amb el
    motiu."""
    reason = _require(by, reason)
    audit.record(VIEWED, actor=by, target=locked.person, reason=reason, request=request)
    identity = json.loads(crypto.decrypt(locked.payload_encrypted))
    records = []
    for charge in (
        Charge.objects.filter(person=locked.person)
        .select_related("department")
        .prefetch_related("payments")
        .order_by("created_at", "pk")
    ):
        records.append(
            {
                "charge": charge,
                "amount": charges.euros(charge.amount_cents),
                "payments": [
                    (payment, charges.euros(payment.amount_cents))
                    for payment in charge.payments.all()
                ],
            }
        )
    return {"identity": identity, "records": records, "files": list(_files(locked))}


# --- Termini de conservació (CA-19.5, RN-90; decisió 085, G-1) -----------------------------


def retention_years() -> int:
    """Es llegeix a cada crida: és un ajust (decisió 115)."""
    return business_settings.get(RETENTION_YEARS)


def _own_records(person_id) -> list[tuple]:
    return [
        # `updated_at`: un càrrec només canvia quan es paga, s'anul·la, es retorna o en canvia
        # l'import.
        (Charge.objects.filter(person=person_id), "created_at", "updated_at"),
        (Payment.objects.filter(charge__person=person_id), "paid_at", "cancellation__cancelled_at"),
    ]


_RECORDS: list = [_own_records]


def register_records(records) -> None:
    """El crida un mòdul amb registres econòmics d'una persona fora de la 00. `records(person_id)`
    torna una llista de `(files, *camps de data)`: l'últim de tots compta per al termini."""
    _RECORDS.append(records)


def _record_dates(person_id):
    """La data de l'últim registre de cada taula, una consulta cada vegada que se'n demana una."""
    for records in _RECORDS:
        for rows, *fields in records(person_id):
            for last in rows.aggregate(*map(Max, fields)).values():
                if isinstance(last, datetime.datetime):
                    last = timezone.localtime(last).date()
                if last is not None:
                    yield last


def last_record_date(locked: LockedIdentity) -> datetime.date:
    """Data de l'últim registre econòmic de la persona. Si no n'hi ha cap (no hauria de passar), la
    del bloqueig."""
    dates = _record_dates(locked.person_id)
    return max(dates, default=timezone.localtime(locked.locked_at).date())


def _limit(last_record: datetime.date, years: int) -> datetime.date:
    return datetime.date(last_record.year + years, 12, 31)


def _in_term(person_id, today) -> bool:
    """Si algun registre encara és dins el termini. Para al primer: les tasques de cada dia miren
    totes les persones esborrades, i gairebé sempre n'hi ha prou amb els càrrecs."""
    years = retention_years()
    return any(today <= _limit(day, years) for day in _record_dates(person_id))


def is_expired(person_id, today) -> bool:
    """Si a la persona ja no li queda termini; sense cap registre econòmic, no n'hi ha."""
    return not _in_term(person_id, today) and any(_record_dates(person_id))


def expires_on(locked: LockedIdentity) -> datetime.date:
    """Últim dia que es conserven: el 31/12 de l'any de l'últim registre més el termini."""
    return _limit(last_record_date(locked), retention_years())


def notify_kept(to: str, text: str, *, actor, kind, pks, view: str = "", perm: str = "") -> None:
    """Un avís a la safata de qui té el permís `to`: dades amb el termini vençut que no s'han
    tocat, els `pks` del model `kind`. No es repeteix cada dia: en surt un de nou quan canvien els
    registres, encara que el text sigui igual. Els de l'últim avís són al registre d'activitat
    (només els identificadors), perquè de la safata es pot treure (ENC-127). Cap nom ni cap
    document. L'enllaç a `view`, només per a qui la pot veure (`perm`)."""
    details = {"kind": kind._meta.label_lower, "ids": sorted(pks)}
    title = _("Dades antigues que cal mirar")
    for account in accounts_with_perm(to, write=True):
        told = AuditEntry.objects.filter(
            action=KEPT_NOTICE, target_type=account._meta.label_lower, target_id=str(account.pk),
            details__kind=details["kind"],
        ).order_by("-pk").first()  # fmt: skip
        if told and told.details == details:
            continue
        url = reverse(view) if view and has_perm(account, perm) else ""
        with transaction.atomic():
            notices.create(account, title, text, url=url)
            audit.record(KEPT_NOTICE, actor=actor, target=account, details=details)


def destroy_expired(today=None) -> int:
    """Destrueix les dades bloquejades amb el termini vençut i en torna el nombre. Cada una, en
    la seva transacció i amb una entrada al registre amb la referència: una que falla no atura les
    altres. Idempotent."""
    today = today or timezone.localdate()
    destroyed = 0
    for candidate in LockedIdentity.objects.select_related("person").order_by("pk"):
        try:
            if _in_term(candidate.person_id, today):
                continue
            with transaction.atomic():
                locked = LockedIdentity.objects.select_for_update().filter(pk=candidate.pk).first()
                if locked is None:
                    continue
                limit = expires_on(locked)
                if today <= limit:
                    continue
                audit.record(
                    DESTROYED,
                    actor=audit.system(DESTROY_ORIGIN),
                    target=candidate.person,
                    details={
                        "reference": candidate.person.anonymous_ref,
                        "retention_years": retention_years(),
                        "last_record_year": limit.year - retention_years(),
                    },
                )
                locked.delete()
            destroyed += 1
        except Exception:
            logger.exception("Destrucció de les dades bloquejades %s", candidate.pk)
    return destroyed


def destroy_expired_files(today=None) -> int:
    """Destrueix els fitxers bloquejats (`FILE_KINDS`) de les persones esborrades amb el termini
    vençut i la identitat ja destruïda; en torna el nombre. Cap fila de cap registre econòmic no
    canvia. No es pot desfer: apagat per defecte (P-1074). Idempotent."""
    if not settings.EXPIRED_INVOICE_PDFS_DESTROY_ENABLED:
        return 0
    today = today or timezone.localdate()
    expired = PrivateFile.objects.filter(
        kind__in=FILE_KINDS,
        deleted_at__isnull=True,
        owner__status=Person.Status.ANONYMISED,
        owner__locked_identity__isnull=True,
    )
    destroyed = 0
    for file in expired.order_by("pk"):
        try:
            if not is_expired(file.owner_id, today):
                continue
            with transaction.atomic():
                files.destroy(file, actor=audit.system(DESTROY_ORIGIN))
            destroyed += 1
        except Exception:
            logger.exception("Destrucció del fitxer bloquejat %s", file.pk)
    return destroyed
