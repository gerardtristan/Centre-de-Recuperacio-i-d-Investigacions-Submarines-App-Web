"""Bloc de material a «Les meves activitats» i a la fitxa de l'activitat (T-M03-15; C10, MT2 i MT7).

Es registra al 02 amb `extensions.register_detail_section`; les pantalles que el pinten són del 02
(T-M02-06 i T-M02-22). Què es veu (M03-4, «Per objecte»; RN-M02-45):

- A «Les meves activitats», el participant veu només el seu material: tipus, peça i talla o litres,
  d'on surt i l'estat; i el que va demanar, amb l'enllaç per canviar-ho mentre és a temps
  (`need_changes`) o a qui ha d'escriure. Cap cost ni preu, tret d'un que ha pujat i espera la seva
  resposta (`price_rises`; ENC-151 b).
- A la fitxa d'administració, qui té MT7 per a aquesta activitat (l'instructor, les seves sessions)
  veu el material de tots els participants, amb el nom. Tampoc cap cost: és de MT12.
- Sense res a mostrar o sense permís, el bloc no surt (`None`).
- L'etapa «Material» de «Com va» (ENC-172, `journey_stages`) segueix la mateixa porta.
"""

from collections import defaultdict

from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.activities import states
from apps.activities.extensions import PLACE_PERSONAL, DetailSection
from apps.activities.models import Enrolment
from apps.core.permissions import has_perm

from . import need_changes, needs, price_rises
from .models import EquipmentAssignment, EquipmentNeed

SECTION_KEY = "equipment.assigned"
PARTICIPANTS = "equipment.participants.view"  # MT7


def _asked_of(activity, person) -> dict | None:
    """El que es demana a la persona i el que va respondre, si hi té una inscripció viva."""
    lines = needs.asked(activity)
    enrolment = Enrolment.objects.filter(
        activity=activity, person=person, status__in=Enrolment.LIVE
    ).first()
    if not lines or enrolment is None:
        return None
    enrolment.activity = activity
    found = need_changes.current(enrolment, lines)
    return {
        "enrolment": enrolment,
        "lines": [
            (line.equipment_type.name, found.get(line.equipment_type.pk))
            for line in lines
            if line.is_required or line.equipment_type.pk in found
        ],
        "over": not states.is_editable(activity),
        "can_change": not need_changes.why_not(enrolment)
        and enrolment.channel != Enrolment.Channel.GUEST,
        "last_day": need_changes.last_day(activity),
        "ask_the_club": need_changes.ask_the_club(),
    }


def section_context(activity, *, place, viewer=None, person=None):
    rows = (
        EquipmentAssignment.objects.filter(activity=activity)
        .exclude(status=EquipmentAssignment.Status.CANCELLED)
        .select_related("equipment_type", "item", "centre", "enrolment__person")
        .order_by("enrolment_id", "equipment_type__name", "pk")
    )
    if place == PLACE_PERSONAL:
        if person is None:
            return None
        rows = rows.filter(enrolment__person=person)
    elif viewer is None or not has_perm(viewer, PARTICIPANTS, activity):
        return None
    rows, personal = list(rows), place == PLACE_PERSONAL
    asked = _asked_of(activity, person) if personal else None
    if not rows and not asked:
        return None
    context = {"activity": activity, "rows": rows, "with_people": not personal, "asked": asked}
    if personal:  # ENC-151 (b): els seus preus que han pujat; apagat, cap
        rises = price_rises.waiting().filter(activity=activity, enrolment__person=person)
        context["price_rises"] = price_rises.cards(
            rises, lambda row: reverse("equipment:price_answer", args=[row.pk])
        )
    return context


SECTION = DetailSection(
    key=SECTION_KEY,
    label=_("Material"),
    template_name="equipment/_material_activitat.html",
    context=section_context,
)


def journey_stages(enrolments, *, viewer=None, permissions=None) -> dict:
    """Per clau d'inscripció, (tot lliurat, quan) del material que el club ha de deixar o llogar.
    Si no en cal, no hi és (P-1309: assignat encara no és fet). El d'un reforç no hi compta."""
    A = EquipmentAssignment
    seen = [
        e.pk
        for e in enrolments
        if viewer is None or has_perm(viewer, PARTICIPANTS, e.activity, permissions=permissions)
    ]
    given, needed = defaultdict(list), defaultdict(set)
    rows = A.objects.filter(enrolment__in=seen, session=None).exclude(status=A.Status.CANCELLED)
    for row in rows:
        given[row.enrolment_id].append(row)
    for need in EquipmentNeed.objects.filter(enrolment__in=seen, brings_own=False, enough=False):
        needed[need.enrolment_id].add(need.equipment_type_id)
    found = {}
    for pk in seen:
        missing = needed[pk] - {r.equipment_type_id for r in given[pk]}
        lent = [r for r in given[pk] if r.origin != A.Origin.OWN]
        if missing or lent:
            done = not missing and all(r.status != A.Status.PLANNED for r in lent)
            when = max((r.delivered_at for r in lent if r.delivered_at), default=None)
            found[pk] = (done, when)
    return found
