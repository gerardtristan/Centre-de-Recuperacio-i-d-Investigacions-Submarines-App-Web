"""Càrrega inicial de l'inventari (T-M03-17; P-M03-G, CA-M03-17; MT13; RN-92, 98 i 101 de la 00).

Un CSV amb cinc columnes (`COLUMNS`), en UTF-8 o Windows-1252 i separat per «;». `preview` no
escriu cap peça i torna un testimoni signat; `confirm` torna a validar-ho tot i ho carrega en una
sola transacció. El fitxer no es desa.

- Un codi que ja és a l'inventari se salta: la peça no es toca mai.
- Un codi repetit dins del fitxer és un error a totes les seves files.
- Sense codi, la peça rep el següent `MAT-NNNN` després de tots els codis del fitxer, també els de
  les files excloses. Com que dues files sense codi no es poden comparar, el mateix contingut no es
  carrega dues vegades.
- Un tipus que no és a la llista activa és un error: no se'n crea cap.
- `undo` esborra les peces d'una càrrega si encara no se n'ha tocat cap; si no, no desfà res.
"""

import csv
import datetime
import hashlib
import io
import json
from collections import Counter

from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import audit
from apps.core import imports as core_imports
from apps.core.imports.bank_statement import MAX_LINES, TOKEN_MAX_AGE
from apps.core.models import ImportBatch, ImportLine
from apps.members.imports import cluber

from . import inventory
from .access import LOAD, require
from .models import EquipmentItem, EquipmentType

COLUMNS = (
    gettext_lazy("Codi"),
    gettext_lazy("Tipus"),
    gettext_lazy("Talla o litres"),
    gettext_lazy("Data de compra"),
    gettext_lazy("Propera revisió"),
)
PREVIEWED = "equipment.inventory_load_previewed"
LOADED = "equipment.inventory_loaded"
UNDONE = "equipment.inventory_load_undone"
NEW, EXISTING, ERROR = "new", "existing", "error"
MAX_CELL = 61  # cap valor vàlid no arriba a 61 caràcters (el tipus en té 60)
_SALT = "apps.equipment.imports"


def _clean(text: str) -> str:
    return " ".join(text.split())[:MAX_CELL]


def _read(data: bytes) -> list:
    """[[fila, cel·les, completa]…]: les cel·les de `COLUMNS` (buides si falten) i si la fila té
    les mateixes columnes que la capçalera."""
    decoded = cluber._decode(data)
    text = decoded[0] if decoded else "\x00"
    if "\x00" in text:
        raise ValidationError(_("El fitxer no és un CSV."))
    rows = []
    try:
        reader = csv.reader(io.StringIO(text, newline=""), delimiter=";", strict=True)
        header = [cluber._fold(_clean(name)) for name in next(reader, [])]
        try:
            index = [header.index(cluber._fold(str(name))) for name in COLUMNS]
        except ValueError:
            raise ValidationError(
                _("El fitxer no té les columnes de la plantilla, separades per «;».")
            ) from None
        for number, cells in enumerate(reader, start=2):
            if not any(cell.strip() for cell in cells):
                continue
            if len(rows) == MAX_LINES:
                raise ValidationError(
                    _("El fitxer té més de %(max)s files: parteix-lo.") % {"max": MAX_LINES}
                )
            values = [_clean(cells[i]) if i < len(cells) else "" for i in index]
            rows.append([number, values, len(cells) == len(header)])
    except csv.Error:
        raise ValidationError(_("El fitxer no és un CSV.")) from None
    if not rows:
        raise ValidationError(_("El fitxer no té cap peça."))
    return rows


def _date(text: str, errors: list) -> datetime.date | None:
    if not text:
        return None
    try:
        return datetime.datetime.strptime(text, "%d/%m/%Y").date()
    except ValueError:
        errors.append(_("«%(text)s» no és una data (dia/mes/any).") % {"text": text})
        return None


def _item(cells, types) -> tuple[EquipmentItem | None, list[str]]:
    """La peça sense desar, amb les mateixes regles que l'alta a mà, o els errors de la fila."""
    code, name, measure, purchased, review = cells
    errors: list[str] = []
    kind = types.get(cluber._fold(name))
    if not name:
        errors.append(_("Falta el tipus de material."))
    elif kind is None:
        errors.append(_("Cap tipus de material actiu no es diu «%(name)s».") % {"name": name})
    dates = {"purchased_on": _date(purchased, errors), "next_review_on": _date(review, errors)}
    if errors:
        return None, errors
    litres = kind.sizing == EquipmentType.Sizing.LITRES
    size = {"litres": measure.replace(",", ".")} if litres else {"size": measure}
    try:
        return inventory.new_item(kind, code, **size, **dates), []
    except ValidationError as error:
        return None, error.messages


def _classify(rows) -> list[dict]:
    types = {cluber._fold(kind.name): kind for kind in EquipmentType.objects.filter(active=True)}
    known = {code.casefold() for code in EquipmentItem.objects.values_list("code", flat=True)}
    repeated = Counter(cells[0].casefold() for _row, cells, _complete in rows if cells[0])
    lines = []
    for row, cells, complete in rows:
        item, errors, result = None, [], ERROR
        if not complete:
            errors = [_("La fila no té el mateix nombre de columnes que la capçalera.")]
        elif repeated[cells[0].casefold()] > 1:
            errors = [_("Aquest codi surt més d'un cop al fitxer.")]
        elif cells[0].casefold() in known:
            result = EXISTING
        else:
            item, errors = _item(cells, types)
            result = NEW if item else ERROR
        shown = list(zip(COLUMNS, cells, strict=True))
        lines.append({"row": row, "shown": shown, "item": item, "errors": errors, "result": result})
    return lines


def _counts(lines) -> dict:
    found = Counter(line["result"] for line in lines)
    return {result: found[result] for result in (NEW, EXISTING, ERROR)}


def _sha(rows) -> str:
    """L'empremta del contingut, no dels bytes: el mateix full desat amb un altre joc de
    caràcters és el mateix fitxer."""
    return hashlib.sha256(json.dumps([content for _row, *content in rows]).encode()).hexdigest()


def _check_not_loaded(sha: str) -> None:
    if ImportBatch.objects.filter(
        kind=ImportBatch.Kind.EQUIPMENT, status=ImportBatch.Status.CONFIRMED, file_sha256=sha
    ).exists():
        raise ValidationError(_("Aquest fitxer ja s'ha carregat: no s'hi afegeix res."))


def preview(data: bytes, *, by, request=None) -> dict:
    """CA-M03-17: cada fila amb el seu resultat i el testimoni per confirmar. No escriu cap
    peça; només l'intent, al registre."""
    require(by, LOAD)
    rows = _read(data)
    sha = _sha(rows)
    _check_not_loaded(sha)
    lines = _classify(rows)
    counts = _counts(lines)
    audit.record(
        PREVIEWED, actor=by, details={"file_sha256": sha, "counts": counts}, request=request
    )
    new = [line["item"] for line in lines if line["result"] == NEW]
    payload = {"by": by.pk, "rows": rows}
    return {
        "lines": lines,
        "counts": counts,
        "without_code": sum(not item.code for item in new),
        "types": sorted(Counter(item.type.name for item in new).items()),
        "token": signing.dumps(payload, salt=_SALT, compress=True),
    }


@transaction.atomic
def confirm(token: str, *, by, exclude_errors=False, request=None) -> int:
    """Carrega les peces noves i en torna el nombre. Si es rebutja, no escriu res."""
    require(by, LOAD)
    try:
        payload = signing.loads(token, salt=_SALT, max_age=TOKEN_MAX_AGE)
    except signing.BadSignature:
        payload = {}
    if payload.get("by") != by.pk:
        raise ValidationError(_("La previsualització ha caducat: torna a pujar el fitxer."))
    inventory.lock_codes()  # ni una altra càrrega ni una alta a mà no agafen cap codi alhora
    sha = _sha(payload["rows"])
    _check_not_loaded(sha)
    lines = _classify(payload["rows"])
    counts = _counts(lines)
    if counts[ERROR] and not exclude_errors:
        raise ValidationError(
            _("Hi ha files amb error: marca que les vols excloure o corregeix el fitxer.")
        )
    items = [line["item"] for line in lines if line["result"] == NEW]
    if not items:
        raise ValidationError(_("No hi ha cap peça nova per carregar."))
    batch = core_imports.open_confirmed(
        ImportBatch.Kind.EQUIPMENT, file_sha256=sha, by=by,
        counts={"new_count": counts[NEW], "duplicate_count": counts[EXISTING],
                "error_count": counts[ERROR], "excluded_count": counts[ERROR]},
    )  # fmt: skip
    results = {
        NEW: ImportLine.Result.NEW,
        EXISTING: ImportLine.Result.DUPLICATE,
        ERROR: ImportLine.Result.EXCLUDED,
    }
    core_imports.add_lines(
        batch, [{"row": line["row"], "result": results[line["result"]]} for line in lines]
    )
    written = [cell for _row, cells, _complete in payload["rows"] for cell in cells]
    inventory.load_items(items, batch=batch, by=by, reserved=written)
    audit.record(
        LOADED, actor=by, target=batch, details={"counts": counts, "file_sha256": sha},
        request=request,
    )  # fmt: skip
    return len(items)


def batches():
    """Les càrregues, de la més recent."""
    return ImportBatch.objects.filter(kind=ImportBatch.Kind.EQUIPMENT).order_by("-pk")


@transaction.atomic
def undo(batch, *, by, reason: str, request=None) -> int:
    """Desfà una càrrega, tot o res, amb el motiu al registre. Torna quantes peces ha esborrat."""
    require(by, LOAD)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Escriu el motiu per desfer la càrrega."))
    locked = ImportBatch.objects.select_for_update().get(pk=batch.pk)
    confirmed = locked.status == ImportBatch.Status.CONFIRMED
    if locked.kind != ImportBatch.Kind.EQUIPMENT or not confirmed:
        raise ValidationError(_("Aquesta càrrega no es pot desfer."))
    pieces = inventory.unload_items(locked)
    core_imports.mark_undone(locked, by=by)
    audit.record(
        UNDONE, actor=by, target=locked, reason=reason, details={"pieces": pieces},
        request=request,
    )  # fmt: skip
    return pieces
