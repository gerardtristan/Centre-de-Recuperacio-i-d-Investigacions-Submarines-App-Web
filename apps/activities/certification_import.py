"""Importació de titulacions des de Cluber (T-M02-31; RN-M02-32; AC29; decisió 115, punt 6).

Llegeix «Titulacio;» i «Especialitats;» de l'exportació de socis (071) i, per a cada titulació:
**nova** (persona trobada pel número de soci o el document, com la importació de socis, i un sol
nivell o especialitat actiu del catàleg amb aquest nom), **ja hi és** (la persona ja la té o el
fitxer la repeteix: no es duplica) o **a revisar** (sense persona, persones diferents, cap nom o
més d'un, o és de qui importa, S-M01-22): la secretaria la carrega a mà. P-945, opció A: diverses
per cel·la separades per «,», «;», «/» o un salt de línia, sense majúscules, accents ni espais de
més; una cel·la sencera que ja casa no es parteix.

`preview` no escriu res. `confirm` exigeix la mateixa empremta (només les quatre columnes
llegides; la d'IBAN no es llegeix mai i el fitxer no es desa) i ho carrega en una transacció,
amb origen `imported` i sense verificar. Apagada com la T-M01-25: només amb
`settings.CLUBER_CERTIFICATIONS_IMPORT_ALLOWED` exactament `True` (la real, només a producció).

Cada importació confirmada és un lot (`ImportBatch`, tipus `certifications`) i cada titulació hi
queda lligada. `undo` el desfà (P-445): esborra les titulacions del lot, amb motiu i registre,
només si cap no s'ha verificat ni té res que hi apunti (P-923, opció més conservadora).
"""

import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import ProtectedError
from django.utils.translation import gettext_lazy as _

from apps.core import audit
from apps.core import imports as core_imports
from apps.core.models import ImportBatch, Person
from apps.core.normalization import normalize_document
from apps.members.imports import cluber, xlsx
from apps.members.services import person_ids_by_member_number

from . import certification_records as records
from . import permissions
from .models import CertificationLevel, DiverCertification, TrainingCatalogueEntry

LEVELS_COLUMN = "Titulacio;"  # el «;» és part del nom de la capçalera de Cluber
SPECIALITIES_COLUMN = "Especialitats;"
PREVIEWED = "activities.certification.import_previewed"
IMPORTED = "activities.certification.imported"
UNDONE = "activities.certification.import_undone"
NEW, EXISTING, REVIEW = "new", "existing", "review"
_SEPARATORS = re.compile(r"[,;/\n]+")
MAX_TEXT = 80  # el text d'una titulació a la pantalla, retallat

MESSAGES = {
    # Fitxer sencer (a més dels de `cluber.MESSAGES`)
    "missing_titles": _("El fitxer no té cap de les columnes «Titulacio;» ni «Especialitats;»."),
    "changed": _("El fitxer no és el de la previsualització. Torna a previsualitzar-lo."),
    "nothing": _("No hi ha cap titulació nova per importar."),
    "blocked": _("La importació de titulacions de Cluber no està activada."),
    "reason_required": _("Cal el motiu per desfer la importació."),
    "not_undoable": _("Aquesta importació ja no es pot desfer."),
    "verified": _(
        "Alguna titulació d'aquesta importació ja s'ha verificat o s'hi ha afegit alguna cosa: "
        "no es desfà res. Corregeix-les a mà a la fitxa de titulacions de cada persona."
    ),
    # A revisar
    "field_count": _("El registre no té el mateix nombre de camps que la capçalera."),
    "no_person": _("No es troba la persona pel número de soci ni pel document."),
    "person_conflict": _("El número de soci i el document apunten a persones diferents."),
    "no_title": _("Cap nivell ni especialitat del catàleg amb aquest nom."),
    "ambiguous_title": _("Més d'un nivell o especialitat del catàleg amb aquest nom."),
    "own": _("És una titulació teva: l'ha de carregar una altra persona."),
}


def is_allowed() -> bool:
    """Com `members.imports.final.is_allowed`: apagada si no és exactament `True`."""
    return getattr(settings, "CLUBER_CERTIFICATIONS_IMPORT_ALLOWED", False) is True


@dataclass(frozen=True)
class Item:
    row: int  # número de registre, amb la capçalera com a 1
    kind: str  # "level" o "speciality"
    text: str
    result: str  # NEW, EXISTING o REVIEW
    reason: str = ""  # clau de MESSAGES, per a REVIEW
    person_id: int | None = None
    target_id: int | None = None


@dataclass
class Preview:
    rejected: str | None = None
    rows: int = 0
    fingerprint: str = ""
    items: list = field(default_factory=list)

    @property
    def counts(self) -> dict:
        counts = Counter(item.result for item in self.items)
        return {"rows": self.rows, **{key: counts[key] for key in (NEW, EXISTING, REVIEW)}}


def _fold(text: str) -> str:
    return " ".join(cluber._fold(text).split())


def _catalogue(model, **filters) -> dict:
    names = defaultdict(list)
    for pk, name in model.objects.filter(active=True, **filters).values_list("pk", "name"):
        names[_fold(name)].append(pk)
    return names


def _pieces(cell: str, catalogue: dict) -> list[str]:
    if not cell or _fold(cell) in catalogue:
        return [cell] if cell else []
    return [piece.strip() for piece in _SEPARATORS.split(cell) if piece.strip()]


def _read(data: bytes):
    """(registres, empremta) o el codi de rebuig. Registre: (fila, número, document, nivells,
    especialitats), o (fila, None) si no té el nombre de camps de la capçalera."""
    if len(data) > cluber.MAX_BYTES:
        return "too_large"
    if xlsx.is_xlsx(data):
        try:
            data = xlsx.to_csv(
                data, required=cluber.REQUIRED_HEADERS, iban_headers=cluber.IBAN_HEADERS,
                header_key=cluber._header_key,
            )  # fmt: skip
        except xlsx.XlsxRejected as error:
            return error.code
    decoded = cluber._decode(data)
    if decoded is None:
        return "encoding"
    text = decoded[0]
    if "\x00" in text:
        return "malformed"
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=";", strict=True)
    try:
        headers = [h.strip() for h in next(reader, [])]
        if not headers or not any(headers):
            return "empty"
        for required in (cluber.NUMBER, cluber.DOCUMENT):
            if required not in headers:
                return "missing_header"
        if LEVELS_COLUMN not in headers and SPECIALITIES_COLUMN not in headers:
            return "missing_titles"
        columns = (cluber.NUMBER, cluber.DOCUMENT, LEVELS_COLUMN, SPECIALITIES_COLUMN)
        index = {h: headers.index(h) for h in columns if h in headers}
        canonical = hashlib.sha256(json.dumps(columns, ensure_ascii=False).encode())
        records_, row = [], 1
        for values in reader:
            if not values:
                continue
            row += 1
            if row - 1 > cluber.MAX_ROWS:
                return "too_many_rows"
            if len(values) != len(headers):
                records_.append((row, None))
                canonical.update(cluber.NEWLINE + b"null")
                continue
            line = [values[index[h]].strip() if h in index else "" for h in columns]
            canonical.update(cluber.NEWLINE + json.dumps(line, ensure_ascii=False).encode())
            records_.append((row, *line))
    except csv.Error:
        return "malformed"
    if not records_:
        return "no_rows"
    return records_, canonical.hexdigest()


def _number(text: str) -> int | None:
    digits = text.lstrip("0")
    if not (text.isascii() and text.isdigit() and 0 < len(digits) <= 10):
        return None
    return int(digits) if int(digits) <= cluber.MAX_MEMBER_NUMBER else None


def _people(records_) -> dict:
    """Fila → (id de la persona, None) o (None, motiu), només amb lectures."""
    readable = [r for r in records_ if r[1] is not None and (r[3] or r[4])]
    numbers = {n for r in readable if (n := _number(r[1])) is not None}
    documents = {d for r in readable if (d := normalize_document(r[2]))}
    by_number = person_ids_by_member_number(numbers) if numbers else {}
    by_document = defaultdict(set)
    for document, pk in Person.objects.filter(
        status=Person.Status.ACTIVE, id_document_number__in=documents
    ).values_list("id_document_number", "pk"):
        by_document[document].add(pk)
    found = {}
    for row, number, document, *_titles in readable:
        candidates = by_document.get(normalize_document(document), set()) | (
            {by_number[n]} if (n := _number(number)) in by_number else set()
        )
        if len(candidates) > 1:
            found[row] = (None, "person_conflict")
        else:
            found[row] = (candidates.pop(), "") if candidates else (None, "no_person")
    return found


def preview(data: bytes, *, by) -> Preview:
    """Què passaria, sense escriure res. AC29 amb «Sí»; sense, «no trobat»."""
    permissions.require(by, permissions.CERTIFICATIONS)
    read = _read(data)
    if isinstance(read, str):
        return Preview(rejected=read)
    records_, fingerprint = read
    result = Preview(rows=len(records_), fingerprint=fingerprint)
    catalogues = {
        "level": _catalogue(CertificationLevel),
        "speciality": _catalogue(TrainingCatalogueEntry, kind="speciality"),
    }
    people = _people(records_)
    held = set(
        DiverCertification.objects.filter(
            person_id__in={pk for pk, _reason in people.values() if pk}, rejected_at=None
        ).values_list("person_id", "level_id", "speciality_id")
    )
    have = {(p, "level", level) for p, level, _ in held}
    have |= {(p, "speciality", speciality) for p, _, speciality in held}
    for row, *fields in records_:
        if fields[0] is None:  # no té el nombre de camps de la capçalera
            result.items.append(Item(row, "", "", REVIEW, "field_count"))
            continue
        person_id, problem = people.get(row, (None, ""))
        for kind, cell in (("level", fields[2]), ("speciality", fields[3])):
            for piece in _pieces(cell, catalogues[kind]):
                ids = catalogues[kind].get(_fold(piece), [])
                target = ids[0] if len(ids) == 1 else None
                key = (person_id, kind, target)
                own = person_id == getattr(by, "person_id", None)
                reason = (
                    problem
                    or (("" if target else "ambiguous_title") if ids else "no_title")
                    or ("own" if own else "")
                )
                if reason:
                    outcome = REVIEW
                else:
                    outcome = EXISTING if key in have else NEW
                    have.add(key)  # una repetida al fitxer ja hi és
                result.items.append(
                    Item(row, kind, piece[:MAX_TEXT], outcome, reason, person_id, target)
                )
    return result


def record_preview(result: Preview, *, by, request=None) -> None:
    """Una entrada per previsualització: només els recomptes i l'empremta, cap valor del fitxer."""
    details = {"rejected": result.rejected, "counts": result.counts}
    if result.fingerprint:
        details["file_sha256"] = result.fingerprint
    audit.record(PREVIEWED, actor=by, details=details, request=request)


def confirm(data: bytes, *, by, fingerprint: str, request=None) -> dict:
    """Carrega les noves amb origen `imported`, sense verificar; tot o res. Torna els recomptes."""
    if not is_allowed():
        raise ValidationError(MESSAGES["blocked"])
    result = preview(data, by=by)
    if result.rejected:
        raise ValidationError(MESSAGES.get(result.rejected) or cluber.MESSAGES[result.rejected])
    if not fingerprint or fingerprint != result.fingerprint:
        raise ValidationError(MESSAGES["changed"])
    new = [item for item in result.items if item.result == NEW]
    if not new:
        raise ValidationError(MESSAGES["nothing"])
    with transaction.atomic():
        locked = Person.objects.select_for_update().filter(pk__in={i.person_id for i in new})
        people = {person.pk: person for person in locked.order_by("pk")}
        levels = CertificationLevel.objects.in_bulk(i.target_id for i in new if i.kind == "level")
        specialities = TrainingCatalogueEntry.objects.in_bulk(
            i.target_id for i in new if i.kind == "speciality"
        )
        loaded = []
        for item in new:
            target = {"level": levels, "speciality": specialities}[item.kind][item.target_id]
            # Amb les persones bloquejades: una altra importació simultània no la duplica.
            if DiverCertification.objects.filter(
                person_id=item.person_id, rejected_at=None, **{item.kind: target}
            ).exists():
                continue
            certification = records.load(
                people[item.person_id], by=by, source=DiverCertification.Source.IMPORTED,
                request=request, **{item.kind: target},
            )  # fmt: skip
            loaded.append(certification.pk)
        counts = {**result.counts, "loaded": len(loaded)}
        batch = core_imports.open_confirmed(
            ImportBatch.Kind.CERTIFICATIONS, file_sha256=fingerprint, by=by,
            counts={"new_count": len(loaded), "matching_count": counts[EXISTING],
                    "error_count": counts[REVIEW]},
        )  # fmt: skip
        DiverCertification.objects.filter(pk__in=loaded).update(import_batch=batch)
        audit.record(
            IMPORTED, actor=by, target=batch,
            details={"counts": counts, "file_sha256": fingerprint}, request=request,
        )  # fmt: skip
    return counts


def batches():
    """Les importacions de titulacions, de la més recent a la més antiga."""
    return ImportBatch.objects.filter(kind=ImportBatch.Kind.CERTIFICATIONS).order_by("-pk")


def undo(batch, *, by, reason: str, request=None) -> int:
    """Desfà un lot confirmat (P-445): esborra les seves titulacions i el marca desfet, tot o res.
    P-923 (opció més conservadora): si alguna ja s'ha verificat o té res que hi apunti (una foto,
    una tramitació), no es desfà res. Torna quantes n'ha esborrat."""
    permissions.require(by, permissions.CERTIFICATIONS)
    if not is_allowed():
        raise ValidationError(MESSAGES["blocked"])
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(MESSAGES["reason_required"])
    with transaction.atomic():
        locked = ImportBatch.objects.select_for_update().get(pk=batch.pk)
        if (
            locked.kind != ImportBatch.Kind.CERTIFICATIONS
            or locked.status != ImportBatch.Status.CONFIRMED
        ):
            raise ValidationError(MESSAGES["not_undoable"])
        loaded = DiverCertification.objects.select_for_update().filter(import_batch=locked)
        if loaded.filter(verified_at__isnull=False).exists():
            raise ValidationError(MESSAGES["verified"])
        try:
            with transaction.atomic():
                count, _deleted = loaded.delete()
        except ProtectedError:
            raise ValidationError(MESSAGES["verified"]) from None
        core_imports.mark_undone(locked, by=by)
        audit.record(
            UNDONE, actor=by, target=locked, reason=reason,
            details={"certifications": count}, request=request,
        )  # fmt: skip
    return count
