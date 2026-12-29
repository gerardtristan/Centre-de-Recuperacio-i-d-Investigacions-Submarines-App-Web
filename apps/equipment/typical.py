"""Material d'una activitat: còpia de la llista per defecte en crear-la i de l'original en
duplicar-la (T-M03-06; RN-M03-17; CA-M03-10; ENC-148). Es connecta al 02 pel `post_save` de
l'activitat i pel senyal `activity_duplicated`; el 03 no escriu mai als models del 02.

Un cop creada, l'activitat té les seves línies i cap canvi a la llista no la toca; sense cap línia,
no demana material. Les llistes són a `lists`."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from apps.activities import states, traits
from apps.activities.models import Activity, Enrolment
from apps.core.permissions import has_perm

from .access import TYPICAL, require
from .lists import NOT_DIVING, Line, default_lines, effective_lines, merge, owner_of, save_line
from .models import ActivityTypicalEquipment, EquipmentList, EquipmentListDefault

ACTIVITY_TYPICAL_CHANGED = "equipment.activity_typical_changed"
NOT_EDITABLE = _("Una activitat feta o cancel·lada no es canvia.")


def initial_lines(activity) -> list[Line]:
    """El que copiaria una activitat nova com aquesta. Sense busseig, cap (RN-M02-70)."""
    return default_lines(**owner_of(activity)) if traits.has(activity, "is_diving") else []


def _own(activity) -> list[Line]:
    rows = ActivityTypicalEquipment.objects.filter(activity=activity)
    return merge(rows.select_related("equipment_type"))


def activity_lines(activity) -> list[Line]:
    """Les línies de l'activitat, per nom de tipus. Sense busseig, cap (RN-M02-70)."""
    return _own(activity) if traits.has(activity, "is_diving") else []


def lines_for(activity) -> list[tuple]:
    """(tipus, quantitat per participant), per nom."""
    return [(x.equipment_type, x.quantity_per_participant) for x in activity_lines(activity)]


def _write(activity, lines) -> None:
    ActivityTypicalEquipment.objects.bulk_create(
        ActivityTypicalEquipment(
            activity=activity,
            equipment_type=line.equipment_type,
            is_required=line.is_required,
            quantity_per_participant=line.quantity_per_participant,
        )
        for line in lines
    )


def on_activity_saved(sender, instance, created, raw=False, **kwargs) -> None:
    if created and not raw:
        _write(instance, initial_lines(instance))


def on_activity_changing(sender, instance, raw=False, update_fields=None, **kwargs) -> None:
    """Un altre tipus d'activitat: les línies es queden, tret que siguin encara les inicials del
    tipus anterior i no hi hagi cap inscripció; llavors passen a ser les del nou. Abans de desar-lo,
    la base de dades encara té l'anterior. En un curs, la fitxa no canvia mai."""
    if raw or "outing_type" not in (update_fields or ()):
        return
    old = Activity.objects.select_related("outing_type").get(pk=instance.pk)
    before, own = activity_lines(old), _own(old)
    enrolled = Enrolment.objects.filter(activity=old).exists()
    replaced = own == initial_lines(old) and not enrolled
    if replaced:
        ActivityTypicalEquipment.objects.filter(activity=old).delete()
        _write(instance, initial_lines(instance))
    after = activity_lines(instance)
    instance.material_notice = _type_notice(instance.outing_type, before, after, replaced, enrolled)


def _type_notice(kind, before, after, replaced, enrolled) -> str:
    """P-1350 (decisió 139): si el material s'ha canviat, i per quina llista, o s'ha conservat, i
    per què. Buit si ni el tipus d'abans ni el d'ara en porten."""
    if not kind.is_diving:
        text = gettext("El tipus nou no porta material: la inscripció ja no en demana.")
        return text if before else ""
    if replaced:
        default = EquipmentListDefault.objects.filter(outing_type=kind).first()
        if default is None and before:
            text = gettext("S'ha tret el material: el tipus «%(kind)s» no té cap llista.")
        elif default is None:
            text = gettext("Continua sense material: el tipus «%(kind)s» no té cap llista.")
        elif after == before:
            text = gettext("El material no canvia: la llista «%(name)s» demana el mateix.")
        else:
            text = gettext("El material s'ha canviat: ara és el de la llista «%(name)s».")
        return text % {"kind": kind.name, "name": default.equipment_list.name if default else ""}
    if not after and enrolled:
        return gettext("Continua sense material: ja s'hi ha inscrit algú i no s'hi afegeix sol.")
    if not after:
        return gettext("Continua sense material: la llista del tipus nou no s'hi afegeix sola.")
    if not before:  # ja en tenia, però el tipus d'abans no era de busseig
        return gettext("L'activitat torna a demanar el material que ja tenia.")
    if enrolled:
        return gettext("El material s'ha conservat: ja s'hi ha inscrit algú.")
    return gettext("El material s'ha conservat: ja no era el de la llista del tipus d'abans.")


def follow_type(activity, *, by) -> list[str]:
    """L'avís d'`on_activity_changing`, amb l'enllaç al material si el compte el pot obrir."""
    text = activity.material_notice
    if not text or not has_perm(by, TYPICAL, activity):
        return [text] if text else []
    url = reverse("administration:equipment_activity_typical", args=[activity.pk])
    return [format_html('{} <a href="{}">{}</a>', text, url, gettext("Material de l'activitat"))]


def on_activity_duplicated(sender, original, copy, **kwargs) -> None:
    """En duplicar (026, RN-M02-21), la còpia té el material de l'original, no el de la llista per
    defecte (CA-M03-10). Les assignacions no es copien mai."""
    ActivityTypicalEquipment.objects.filter(activity=copy).delete()
    _write(copy, _own(original))


@transaction.atomic
def set_activity_lines(activity, quantities, *, by) -> None:
    """MT5 sobre l'activitat: `{tipus: quantitat}` o `{tipus: (quantitat, obligatori)}`; amb 0, el
    tipus es treu, i un tipus que no hi surt es queda igual. Cada canvi va al registre amb el valor
    anterior. No toca les necessitats de qui ja està inscrit ni cap càrrec."""
    require(by, TYPICAL, activity)
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    if not states.is_editable(locked):
        raise ValidationError(NOT_EDITABLE)
    if not traits.has(locked, "is_diving"):
        raise ValidationError(NOT_DIVING)
    before = {line.equipment_type: line for line in _own(locked)}
    for equipment_type, value in quantities.items():
        if not isinstance(value, tuple):  # la quantitat sola conserva si és obligatori
            line = before.get(equipment_type)
            value = (value, line.is_required if line else True)
        rows = ActivityTypicalEquipment.objects.filter(
            activity=locked, equipment_type=equipment_type
        )
        save_line(rows, *value, by=by, action=ACTIVITY_TYPICAL_CHANGED, target=locked,
                  activity=locked, equipment_type=equipment_type)  # fmt: skip


@transaction.atomic
def add_list(activity, equipment_list, *, by) -> None:
    """Hi ajunta les línies d'una altra llista (`lists.merge`): no en treu ni n'abaixa cap de les
    que ja hi ha. És una còpia, com la de la llista per defecte."""
    require(by, TYPICAL, activity)
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    chosen = EquipmentList.objects.get(pk=equipment_list.pk)
    if not chosen.active:
        raise ValidationError(_("Aquesta llista és arxivada."))
    lines = merge([*_own(locked), *effective_lines(chosen)])
    together = {x.equipment_type: (x.quantity_per_participant, x.is_required) for x in lines}
    set_activity_lines(locked, together, by=by)
