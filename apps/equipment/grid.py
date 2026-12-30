"""La graella de la pestanya «Material» d'una activitat (ENC-150, decisió 134): participants per
tipus de material. Cada cel·la diu què va demanar la persona (`EquipmentNeed`, T-M03-07) i d'on
surt el que té assignat. Només llegeix: qui la crida ha comprovat MT7 i en dona les inscripcions.

Les columnes són els tipus de la llista de l'activitat (`typical.activity_lines`) i els que algú hi
va demanar o hi té, encara que ja no siguin a la llista. Cap consulta per persona ni per cel·la.

`state` d'una cel·la:
- `assigned`: té totes les unitats que calen (`have` de `wanted`), del club, del centre o pròpies;
- `own`: va dir que porta el seu;
- `missing`: va dir que el necessita i encara n'hi falten;
- `unanswered`: és obligatori i no va respondre, que no vol dir que en porti;
- `none`: no el demana: és opcional (ENC-148) o no és a la llista.

En calen les de la llista de l'activitat, si la persona ha dit que ho necessita; si no, una. Si qui
porta el material ha marcat que no li cal res més (`EquipmentNeed.enough`), les que té. Compten
les previstes, les lliurades i les retornades; una que no s'ha fet servir, només quan l'activitat ja
s'ha fet, que és la quantitat real (MT10) i no una peça per substituir.

El material d'una classe de reforç (RN-M03-19) surt a `rows`, però no cobreix el de l'activitat. Als
cursos, el que s'assigna classe per classe sí: compten les unitats de la classe que en té més, i no
la suma, perquè cada dia torna.

`missing` diu què falta; també ho fa servir el tancament (`closing`, P-1358).

`piece` ho posa en la forma de la peça comuna `equipment/_graella_material.html` (§6.48).
"""

from collections import Counter

from django.utils import timezone
from django.utils.formats import localize
from django.utils.text import capfirst
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.activities.models import Activity, Enrolment

from . import assignments
from .measures import same_measure
from .models import EquipmentAssignment
from .needs import needs_of
from .typical import activity_lines

ASSIGNED, OWN, MISSING = "assigned", "own", "missing"
UNANSWERED, NONE = "unanswered", "none"
ORIGIN = EquipmentAssignment.Origin
S = EquipmentAssignment.Status
# Les paraules de la peça.
FROM = {ORIGIN.CLUB: "club", ORIGIN.RENTED: "centre", ORIGIN.OWN: "propi"}
WITHOUT = {
    OWN: "propi", MISSING: "per_assignar", UNANSWERED: "sense_resposta", NONE: "no_demanat",
}  # fmt: skip


def _measure(thing) -> str:
    """La talla o els litres d'una peça o del que va demanar la persona."""
    return thing.size or (f"{localize(thing.litres)} l" if thing.litres else "")


ENOUGH = gettext_lazy("No li cal res més")


def said(need) -> str:
    """El que va respondre la persona."""
    if need.brings_own:
        return _("porta el seu")
    if need.size:
        return _("talla %(size)s") % {"size": need.size}
    return _measure(need) or _("el necessita")


def answer(need, required) -> str:
    """Sense resposta a un obligatori, ho diu: mai com si en portés."""
    if need is None:
        return _("No ha respost si el necessita") if required else _("No el demana")
    text = _("Va dir: %(answer)s") % {"answer": said(need)}
    return f"{text}. {ENOUGH}" if need.enough else text


def what(row, need) -> str:
    """La peça i la mida, o el centre i la mida que va demanar, la de la llista de lloguer. Cap
    cost ni preu."""
    parts = []
    if row.item:
        parts = [row.item.code, _measure(row.item)]
    elif row.centre:
        parts = [row.centre.name, _measure(need) if need else ""]
    if _reinforcement(row):
        parts.append(_("classe de reforç"))
    elif row.session_id:
        day = timezone.localdate(row.session.starts_at)
        parts.append(_("classe del %(day)s") % {"day": f"{day:%d/%m/%Y}"})
    return " · ".join(filter(None, parts))


def _reinforcement(row) -> bool:
    return row.session_id is not None and row.session.reinforcement_for_id is not None


def counts(row, activity) -> bool:
    if _reinforcement(row) or row.status == S.CANCELLED:
        return False
    done = activity.status in (Activity.Status.DONE, Activity.Status.CLOSED)
    return done or row.status != S.NOT_USED


def _state(enrolment, need, complete, required) -> str:
    if complete:
        return ASSIGNED
    if need is not None and need.brings_own:
        return OWN
    if enrolment.status != Enrolment.Status.CONFIRMED:  # ja no se li pot assignar res
        return NONE
    if need is not None:
        return NONE if need.enough else MISSING
    return UNANSWERED if required else NONE


def build(activity, enrolments) -> dict:
    """`{"types": [tipus], "people": [{"enrolment", "cells": [cel·la]}]}`; cada cel·la, `{"key",
    "enrolment", "type", "line", "need", "answer", "rows", "have", "wanted", "state"}`, en l'ordre
    de `types`; `line` és la línia de l'activitat, o `None` si ja no hi és. Cada fila porta si
    compta a `row.counts`, què és a `row.what` i, si no es pot fer servir, el perquè a `row.blocked`
    (CA-M03-12)."""
    today, enrolments = timezone.localdate(), list(enrolments)
    shown = {enrolment.pk for enrolment in enrolments}
    lines = {x.equipment_type.pk: x for x in activity_lines(activity) if x.equipment_type.active}
    types = {pk: line.equipment_type for pk, line in lines.items()}
    needs, rows = {}, {}
    for need in needs_of(activity).filter(enrolment__in=shown):
        types.setdefault(need.equipment_type_id, need.equipment_type)
        needs[need.enrolment_id, need.equipment_type_id] = need
    for row in (
        EquipmentAssignment.objects.filter(activity=activity, enrolment__in=shown)
        .exclude(status=S.CANCELLED)
        .select_related("activity", "session", "equipment_type", "item", "centre")
        .order_by("pk")
    ):
        types.setdefault(row.equipment_type_id, row.equipment_type)
        row.blocked = assignments.blocked(row, today)
        row.counts = counts(row, activity)
        row.what = what(row, needs.get((row.enrolment_id, row.equipment_type_id)))
        rows.setdefault((row.enrolment_id, row.equipment_type_id), []).append(row)
    columns = [line.equipment_type for line in lines.values()]
    columns += sorted((t for pk, t in types.items() if pk not in lines), key=lambda t: t.name)

    def cell(enrolment, kind):
        place = (enrolment.pk, kind.pk)
        need, given, line = needs.get(place), rows.get(place, []), lines.get(kind.pk)
        required = line is not None and line.is_required
        needs_it = need is not None and not need.brings_own
        confirmed = enrolment.status == Enrolment.Status.CONFIRMED
        wanted = line.quantity_per_participant if line and needs_it and confirmed else 1
        by_session = Counter(row.session_id for row in given if row.counts)
        have = by_session.pop(None, 0) + max(by_session.values(), default=0)
        if needs_it and need.enough:
            wanted = min(wanted, have)
        return {
            "key": f"{enrolment.pk}-{kind.pk}",
            "enrolment": enrolment,
            "type": kind,
            "line": line,
            "need": need,
            "answer": answer(need, required),
            "rows": given,
            "have": have,
            "wanted": wanted,
            "state": _state(enrolment, need, have and have >= wanted, required),
        }

    people = [{"enrolment": e, "cells": [cell(e, kind) for kind in columns]} for e in enrolments]
    return {"types": columns, "people": people}


def missing(material) -> list[dict]:
    """Les cel·les de `build` on algú necessita material i encara no el té tot."""
    return [
        cell
        for person in material["people"]
        for cell in person["cells"]
        if cell["state"] == MISSING
    ]


def _as_asked(row, need) -> bool:
    """El que té és el que va demanar: no cal repetir-ho."""
    if need is None or need.brings_own:
        return need is not None and row.origin == ORIGIN.OWN
    return row.origin == ORIGIN.RENTED or bool(row.item and same_measure(row.item, need))


def _action(rows) -> dict | None:
    """El pas següent, d'una en una: primer, lliurar-les; després, retornar-les."""
    for row in rows:
        if row.status == S.PLANNED and not row.blocked:
            return {"text": _("Lliura"), "url": "", "camps": {"lliura": row.pk}}
    for row in rows:
        if row.status == S.DELIVERED:
            return {"text": _("Retorna"), "url": "", "camps": {"retorna": row.pk}}
    return None


def _piece_cell(cell, can_assign) -> dict:
    need, rows, state = cell["need"], cell["rows"], cell["state"]
    main = next((row for row in rows if row.counts), None) if state == ASSIGNED else None
    if state == NONE and rows:  # només en té d'una classe de reforç
        main = rows[0]
    detail, notes = "", []
    if main:
        detail = main.what
        notes.append(main.get_status_display())
        if not _as_asked(main, need):
            notes.append(cell["answer"])
        elif need.enough:
            notes.append(str(ENOUGH))
    elif state == MISSING:
        detail = said(need)
        if cell["wanted"] > 1:
            units = _("%(have)s de %(wanted)s") % {"have": cell["have"], "wanted": cell["wanted"]}
            detail = f"{units} · {detail}"
    elif need and need.enough:  # no en té cap, i no li cal
        notes.append(str(ENOUGH))
    notes += [f"{row.what}: {row.get_status_display()}" for row in rows if row is not main]
    notes += [str(capfirst(row.blocked)) for row in rows if row.blocked]
    # Qui porta el material també obre la d'un opcional que ningú no ha demanat: el pot demanar.
    enough = need and need.enough
    opens = rows or state != NONE or enough or (can_assign and cell["line"])
    return {
        "tipus": cell["type"].name,
        "estat": FROM[main.origin] if main else WITHOUT[state],
        "detall": detail,
        "nota": " · ".join(notes),
        "alerta": any(row.blocked for row in rows),
        "accio": _action([row for row in rows if row.session_id is None]) if can_assign else None,
        "url": f"?casella={cell['key']}" if opens else "",
    }


def piece(material, can_assign) -> dict:
    """El de `build`, per a la peça de la graella; les accions de dalt les hi posa la vista. Amb MT6
    (`can_assign`), cada cel·la porta el pas següent, que és el mateix POST que a la casella."""

    def note(enrolment):
        if enrolment.status == Enrolment.Status.CONFIRMED:
            return ""
        return _("inscripció: %(status)s") % {"status": enrolment.get_status_display()}

    return {
        "tipus": [{"nom": kind.name} for kind in material["types"]],
        "files": [
            {
                "id": person["enrolment"].pk,
                "nom": str(person["enrolment"].person),
                "nota": note(person["enrolment"]),
                "celles": [_piece_cell(cell, can_assign) for cell in person["cells"]],
            }
            for person in material["people"]
        ],
    }
