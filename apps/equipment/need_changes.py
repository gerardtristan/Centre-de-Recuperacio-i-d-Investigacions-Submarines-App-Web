"""Canviar el que es va demanar en inscriure's (ENC-150, criteri 3; decisió 134; P-1361).

- **El participant** (`change_own`), des de la seva inscripció i amb el seu compte personal, fins a
  `equipment.needs_edit_until_days` dies abans de l'activitat (VC-88; amb 0, fins al primer dia).
  Mai una inscripció de convidat ni la d'una altra persona (P-1360). El material que ja té
  assignat, tampoc: se li diu que escrigui al club (P-1359).
- **Qui porta el material** (`change_for`; MT6 per a l'activitat), d'un tipus, mentre l'activitat no
  sigui tancada ni cancel·lada. No treu cap peça ni toca cap càrrec: la pantalla n'avisa.

- **Qui porta el material** també pot marcar que a algú no li cal res més, encara que li faltin
  unitats (`mark_enough`; RN-M03-13, P-1358). Si després canvia el que demana, la marca cau.

Les respostes es comproven com en inscriure's (`needs.answers`). `seen` és el que ensenyava la
pantalla (`state`): si algú ho ha canviat entremig, no es desa res. Cada canvi queda al registre
d'activitat, amb el valor anterior.
"""

import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.accounts.models import Account
from apps.activities import enrolment as enrolments
from apps.activities import states
from apps.activities.models import Activity, Enrolment
from apps.core import audit, business_settings

from . import needs
from .access import require
from .assignments import ASSIGN
from .models import EquipmentAssignment, EquipmentNeed

UNTIL = "equipment.needs_edit_until_days"  # VC-88
CHANGED = "equipment.need_changed"
S = EquipmentAssignment.Status
OVER = gettext_lazy("L'activitat ja s'ha fet o s'ha cancel·lat.")
ENDED = gettext_lazy("Aquesta inscripció ja no està activa.")
REFUSED = "ja no el vol"  # al registre, com `_said`
ENOUGH = "no li cal res més"  # al registre, com `_said`
NOTHING = gettext_lazy("No hi havia cap canvi per desar.")
MOVED = gettext_lazy("Algú ho ha canviat mentre ho miraves. Torna-ho a mirar.")


def last_day(activity) -> datetime.date:
    return activity.starts_on - datetime.timedelta(days=business_settings.get(UNTIL))


def ask_the_club() -> str:
    return _("Si cal canviar-ho, escriu al club: %(address)s.") % {
        "address": settings.EMAIL_REPLY_TO
    }


def is_holder(by, enrolment) -> bool:
    """El compte personal de qui és inscrit, i mai una inscripció de convidat (decisió 021)."""
    return (
        isinstance(by, Account)
        and by.kind == Account.Kind.PERSONAL
        and by.person_id == enrolment.person_id
        and enrolment.channel != Enrolment.Channel.GUEST
    )


def why_not(enrolment, now=None) -> str:
    """Per què el participant ja no ho pot canviar; buit, si pot."""
    if enrolment.status not in Enrolment.LIVE:
        return str(ENDED)
    if not states.is_editable(enrolment.activity):
        return str(OVER)
    day = last_day(enrolment.activity)
    if timezone.localdate(now) <= day:
        return ""
    return _("El termini era el %(day)s.") % {"day": f"{day:%d/%m/%Y}"} + f" {ask_the_club()}"


def why_not_for(enrolment, asked) -> str:
    """Per què qui porta el material no ho pot canviar. `asked`: si l'activitat demana el tipus."""
    if enrolment.activity.status in (Activity.Status.CANCELLED, Activity.Status.CLOSED):
        why = _("L'activitat ja s'ha tancat o s'ha cancel·lat.")
    elif enrolment.status != Enrolment.Status.CONFIRMED:  # els altres no són a la graella (P-1362)
        why = _("Aquesta inscripció no està confirmada.")
    elif not asked:
        why = _("Aquesta activitat ja no demana aquest material.")
    else:
        return ""
    return _("No s'ha desat res. %(why)s") % {"why": why}


def current(enrolment, lines) -> dict:
    """{tipus: el que va demanar}, dels tipus de `lines`."""
    kinds = [line.equipment_type for line in lines]
    rows = EquipmentNeed.objects.filter(enrolment=enrolment, equipment_type__in=kinds)
    return {need.equipment_type_id: need for need in rows}


def state(found) -> str:
    return "|".join(
        f"{pk}:{need.brings_own:d}:{need.size}:{need.litres}" for pk, need in sorted(found.items())
    )


def assigned(enrolment):
    """El material de l'activitat que ja té assignat."""
    return EquipmentAssignment.objects.filter(
        enrolment=enrolment, session=None, status__in=(S.PLANNED, S.DELIVERED, S.RETURNED)
    ).select_related("equipment_type")


def _said(need) -> str:
    if need is None:
        return ""
    measure = need.size or (f"{need.litres} l" if need.litres else "")
    return " · ".join(filter(None, ["el porta" if need.brings_own else "el necessita", measure]))


def _refused(row) -> set:
    """Els tipus dels quals va dir «Ja no el vol» i que des de llavors no se li han assignat."""
    from . import handover  # `handover` ja importa aquest mòdul

    found = {
        kind: when for (who, kind), when in handover.refused(row.activity).items() if who == row.pk
    }
    for given in assigned(row).filter(equipment_type__in=found):
        if given.created_at > found.get(given.equipment_type_id, given.created_at):
            del found[given.equipment_type_id]
    return set(found)


def _lock(enrolment) -> Enrolment:
    """L'activitat abans que la inscripció, com qui assigna: mentrestant ningú no hi assigna res."""
    activity = enrolments.lock(enrolment.activity)
    row = Enrolment.objects.select_for_update(of=("self",)).get(pk=enrolment.pk)
    row.activity = activity
    return row


def _save(row, lines, data, *, by, seen, fixed=(), request=None) -> list[str]:
    before = current(row, lines)
    if seen != state(before):
        raise ValidationError(MOVED)
    after = {need.equipment_type_id: need for need in needs.answers(lines, data)}
    changed, refused = [], _refused(row) - set(fixed)
    for line in lines:
        kind = line.equipment_type
        old, new = before.get(kind.pk), after.get(kind.pk)
        if new is None and old is not None and old.brings_own:
            continue  # ara és opcional i només es pot dir si el vol: que el porta no es perd
        again = kind.pk in refused and new and not new.brings_own  # torna a demanar el mateix
        if _said(old) != _said(new) or again:
            changed.append((kind, old, new))
    if stuck := [kind.name for kind, _old, _new in changed if kind.pk in fixed]:
        text = _("Ja tens material assignat i no ho pots canviar des d'aquí: %(names)s.")
        raise ValidationError(f"{text % {'names': ', '.join(stuck)}} {ask_the_club()}")
    for kind, old, new in changed:
        said = _said(old) if _said(old) != _said(new) else REFUSED
        if old:
            old.delete()
        if new:
            new.enrolment = row
            new.save()
        audit.record(
            CHANGED, actor=by, target=row, field=kind.name, old=said, new=_said(new),
            details={"equipment_type": kind.pk, "needed": bool(new and not new.brings_own)},
            request=request,
        )  # fmt: skip
    return [kind.name for kind, _old, _new in changed]


@transaction.atomic
def change_own(enrolment, data, *, by, seen, now=None, request=None) -> list[str]:
    """Els noms del que ha canviat. `data`: totes les respostes, com en inscriure's."""
    if not is_holder(by, enrolment):
        raise Http404
    row = _lock(enrolment)
    if why := why_not(row, now):
        raise ValidationError(why)
    fixed = set(assigned(row).values_list("equipment_type", flat=True))
    lines = needs.asked(row.activity)
    return _save(row, lines, data, by=by, seen=seen, fixed=fixed, request=request)


@transaction.atomic
def change_for(enrolment, equipment_type, data, *, by, seen, request=None) -> list[str]:
    require(by, ASSIGN, enrolment.activity)
    row = _lock(enrolment)
    lines = [line for line in needs.asked(row.activity) if line.equipment_type == equipment_type]
    if why := why_not_for(row, lines):
        raise ValidationError(why)
    return _save(row, lines, data, by=by, seen=seen, request=request)


@transaction.atomic
def mark_enough(enrolment, equipment_type, enough, *, by, request=None) -> None:
    """P-1358 (RN-M03-13): amb el que té en té prou, o torna a comptar tot el que va demanar."""
    require(by, ASSIGN, enrolment.activity)
    row = _lock(enrolment)
    if why := why_not_for(row, asked=True):
        raise ValidationError(why)
    need = EquipmentNeed.objects.filter(
        enrolment=row, equipment_type=equipment_type, brings_own=False
    ).first()
    if need is None:
        raise ValidationError(MOVED)
    if need.enough == enough:
        return
    need.enough = enough
    need.save(update_fields=["enough"])
    said, marked = _said(need), f"{_said(need)} · {ENOUGH}"
    audit.record(
        CHANGED, actor=by, target=row, field=equipment_type.name, request=request,
        old=said if enough else marked, new=marked if enough else said,
        details={"equipment_type": equipment_type.pk, "enough": enough},
    )  # fmt: skip
