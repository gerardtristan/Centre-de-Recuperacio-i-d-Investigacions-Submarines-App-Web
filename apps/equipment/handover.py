"""Lliurar, retornar i quantitats reals (T-M03-09 i T-M03-12; P-M03-D passos 6-7; P-M03-E;
RN-M03-12; HU-M03-11; MT6 i MT10).

- Transicions (RN-M03-12): `planned → delivered → returned`; `planned → not_used / cancelled`;
  `delivered → not_used` (no s'ha fet servir). Cada canvi queda al registre amb l'estat anterior.
- Una peça de baixa, en revisió, amb la revisió vençuda abans de l'últim dia o que aquells dies és
  en una altra activitat (ENC-095) no es lliura, i l'assignació surt marcada on el responsable la
  veu (`assignments.blocked`; CA-M03-12, RN-M03-02 i 03). Tampoc abans d'hora, si d'aquí al final
  dels seus dies la peça és d'algú altre (`assignments.taken`; decisió 132).
- En retornar una peça del club, torna a estar disponible o passa a revisió (no es pot assignar).
- `mark_not_used` és la quantitat real (MT10): una assignació que no s'ha fet servir no compta al
  cost (RN-M03-09) ni al registre de la persona.
- `used_by(person)`: per activitat, el material fet servir (lliurat o retornat): tipus, talla o
  litres i origen. Només de la mateixa persona; qui el mostri respon de fer-ho només a ella.
"""

import datetime

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.activities.models import Activity, Enrolment
from apps.activities.states import EDITABLE_STATUSES
from apps.core import audit, business_settings
from apps.core.models import AuditEntry
from apps.core.permissions import effective_permissions, has_perm

from . import inventory, need_changes, rental_charges
from .access import require
from .assignments import blocked, taken
from .detail import PARTICIPANTS
from .models import EquipmentAssignment, EquipmentItem, EquipmentNeed

ASSIGN = "equipment.assignments.manage"  # MT6
ACTUAL = "equipment.actual_quantities"  # MT10
STATUS_CHANGED = "equipment.assignment_status_changed"
REFUSED = _("Ja no el vol")
S = EquipmentAssignment.Status
TRANSITIONS = {
    S.PLANNED: {S.DELIVERED, S.NOT_USED, S.CANCELLED},
    S.DELIVERED: {S.RETURNED, S.NOT_USED},
}
USED = (S.DELIVERED, S.RETURNED)


def _move(assignment, to, *, by, code, reason="", details=None, **fields) -> EquipmentAssignment:
    if code is not None:
        require(by, code, assignment.session or assignment.activity)
    with transaction.atomic():
        # La peça abans que l'assignació, com qui assigna: si no, s'esperarien l'un a l'altre.
        item = inventory.lock_item(assignment.item_id) if assignment.item_id else None
        row = EquipmentAssignment.objects.select_for_update().get(pk=assignment.pk)
        row.item = item
        if to not in TRANSITIONS.get(row.status, ()):
            raise ValidationError(_("Aquest canvi d'estat de l'assignació no és permès."))
        old, row.status = row.status, to
        for name, value in fields.items():
            setattr(row, name, value)
        row.save()
        audit.record(
            STATUS_CHANGED, actor=by, target=row, field="status", old=old, new=to, reason=reason,
            details=details,
        )  # fmt: skip
    return row


@transaction.atomic
def deliver(assignment, *, by, now=None) -> EquipmentAssignment:
    now = now or timezone.now()
    row = _move(assignment, S.DELIVERED, by=by, code=ASSIGN, delivered_at=now)
    if why := blocked(row, timezone.localdate(now)):
        raise ValidationError(_("No es pot lliurar: %(why)s.") % {"why": why})
    if row.item and taken(row, row.period):
        raise ValidationError(_("No es pot lliurar encara: abans, la peça és d'algú altre."))
    return row


def give_back(assignment, *, by, to_review=False, note="", now=None) -> EquipmentAssignment:
    """Retorna la peça (P-M03-D pas 7): disponible o a revisió."""
    note = (note or "").strip()
    with transaction.atomic():
        row = _move(
            assignment, S.RETURNED, by=by, code=ASSIGN, reason=note,
            returned_at=now or timezone.now(),
        )  # fmt: skip
        if row.item_id and to_review:
            inventory._set_status(row.item, EquipmentItem.Status.IN_REVIEW, by=by, reason=note)
    return row


@transaction.atomic
def mark_not_used(assignment, *, by) -> EquipmentAssignment:
    """No s'ha fet servir (P-M03-E pas 1; MT10), i no es desfà. Una peça del club ja no es paga: el
    càrrec s'anul·la o, si és pagat, se'n proposa la devolució (P-1390). El lloguer, igualment."""
    row = _move(assignment, S.NOT_USED, by=by, code=ACTUAL)
    rental_charges.void_for(row, _("El material no s'ha fet servir."), by=by)
    return row


@transaction.atomic
def cancel(assignment, *, by, reason="", refused=False) -> EquipmentAssignment:
    """`refused`: la persona ja no el vol. Queda al registre i les accions en bloc no n'hi tornen a
    assignar (ENC-150 b)."""
    reason = (reason or "").strip() or (str(REFUSED) if refused else "")
    if not reason:
        raise ValidationError(_("Cal el motiu de la cancel·lació."))
    assignment = _move(assignment, S.CANCELLED, by=by, code=ASSIGN, reason=reason,
                       details={"refused": True} if refused else None)  # fmt: skip
    rental_charges.void_for(assignment, reason, by=by)  # T-M03-16
    return assignment


@transaction.atomic
def give_up(assignment, *, by, reason) -> EquipmentAssignment:
    """La mateixa persona no la vol pel preu nou (ENC-151 b): com `cancel` amb `refused`, sense cap
    permís. Qui la crida ha comprovat que és seva."""
    assignment = _move(
        assignment, S.CANCELLED, by=by, code=None, reason=reason, details={"refused": True}
    )
    rental_charges.void_for(assignment, reason, by=by)
    return assignment


def refused(activity) -> dict:
    """Quan es va treure cada cosa que la persona ja no volia: `{(inscripció, tipus): moment}`. Ho
    diu el registre d'activitat, com als lloguers trets (`rentals.removed`). Si després s'ha tornat
    a demanar (`need_changes`), ja no hi és."""
    rows = {
        str(pk): place
        for pk, *place in EquipmentAssignment.objects.filter(
            activity=activity, session=None, status=S.CANCELLED
        ).values_list("pk", "enrolment", "equipment_type")
    }
    entries = AuditEntry.objects.filter(
        target_type=EquipmentAssignment._meta.label_lower, target_id__in=rows,
        action=STATUS_CHANGED, details__refused=True,
    ).order_by("created_at")  # fmt: skip
    found = {tuple(rows[entry.target_id]): entry.created_at for entry in entries}
    asked_again = AuditEntry.objects.filter(
        target_type=Enrolment._meta.label_lower, target_id__in={str(pk) for pk, _kind in found},
        action=need_changes.CHANGED, details__needed=True,
    )  # fmt: skip
    for entry in asked_again:
        place = (int(entry.target_id), entry.details["equipment_type"])
        if place in found and entry.created_at > found[place]:
            del found[place]
    return found


def used_by(person) -> list[dict]:
    """`equipment.used_by` (M03-8): per activitat, el material fet servir per la persona."""
    rows = (
        EquipmentAssignment.objects.filter(enrolment__person=person, status__in=USED)
        .select_related("activity", "equipment_type", "item")
        .order_by("activity__starts_on", "activity_id", "equipment_type__name", "pk")
    )
    found: dict[int, dict] = {}
    for row in rows:
        entry = found.setdefault(row.activity_id, {"activity": row.activity, "items": []})
        entry["items"].append({
            "type": row.equipment_type.name,
            "size": row.item.size if row.item else "",
            "litres": row.item.litres if row.item else None,
            "origin": row.origin,
        })  # fmt: skip
    return list(found.values())


UNRETURNED_DAYS = "equipment.unreturned_after_days"  # VC-29


def unreturned(today):
    """RN-M03-14: assignacions lliurades i no retornades quan ja han passat els dies de l'ajust
    `equipment.unreturned_after_days` des de l'últim dia (de l'activitat o de la sessió). Les farà
    servir l'avís diari del responsable (plantilla i tasca de la cua, torn del nucli)."""
    days = business_settings.get(UNRETURNED_DAYS, today)
    limit = today - datetime.timedelta(days=days)
    return (
        EquipmentAssignment.objects.filter(status=S.DELIVERED, period__endswith__lte=limit)
        .select_related("activity", "item", "equipment_type")
        .order_by("activity__ends_on", "pk")
    )


def _visible(account, activities) -> list:
    """Les que el compte pot veure (MT7 per objecte), amb els permisos llegits un sol cop.

    shortcut: amb l'abast «les seves sessions» encara és una consulta per activitat; si un
    instructor en té moltes, filtrar-les amb `taught_by` del 02."""
    perms = effective_permissions(account)
    return [row for row in activities if has_perm(account, PARTICIPANTS, row, permissions=perms)]


def unreturned_activities(account) -> list:
    """Les activitats amb material d'`unreturned` que el compte pot veure (MT7 per objecte), per a
    «Material dels participants» amb el filtre «Material no retornat a temps» (ENC-029)."""
    found = {row.activity_id: row.activity for row in unreturned(timezone.localdate())}
    return _visible(account, found.values())


def unreturned_count(account) -> int:
    """Cua de feina de l'Inici (ENC-029): activitats, com les files de la llista, i no peces."""
    return len(unreturned_activities(account))


def to_prepare(account) -> list:
    """Les activitats publicades que comencen dins dels dies de VC-99, o que ja es fan, on algú amb
    plaça va dir que necessita material i encara no en té cap d'aquell tipus (MAN-91): «Material
    dels participants» amb el filtre «Material per preparar». Només les que el compte pot veure.

    shortcut: no mira si en calen dues unitats; la graella de l'activitat (`grid`) ja ho diu. Si cal
    saber-ho des d'aquí, comptar les quantitats de `typical.activity_lines`."""
    today = timezone.localdate()
    until = today + datetime.timedelta(
        days=business_settings.get(business_settings.WORK_QUEUE_DAYS)
    )
    given = EquipmentAssignment.objects.filter(
        enrolment=OuterRef("enrolment"), equipment_type=OuterRef("equipment_type"),
        status__in=(S.PLANNED, S.DELIVERED, S.RETURNED), session__reinforcement_for=None,
    )  # fmt: skip
    missing = EquipmentNeed.objects.filter(
        ~Exists(given), enrolment__activity=OuterRef("pk"), brings_own=False, enough=False,
        enrolment__status=Enrolment.Status.CONFIRMED,
    )  # fmt: skip
    found = Activity.objects.filter(
        Exists(missing), status__in=EDITABLE_STATUSES, starts_on__lte=until, ends_on__gte=today
    ).order_by("starts_on", "pk")
    return _visible(account, found)


def to_prepare_count(account) -> int:
    """Cua de feina de l'Inici (MAN-91): activitats, com les files de la llista, i no peces."""
    return len(to_prepare(account))
