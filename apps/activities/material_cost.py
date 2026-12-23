"""Cost de material previst d'una activitat (part de servei de la T-M02-40; RN-M02-43; CA-M02-45;
AC23).

- `copy_standard(activity)`: en crear l'activitat, `standard_material_cost_cents` i
  `material_cost_cents` prenen el cost estàndard per participant que calcula el 03
  (`extensions.standard_material_cost`); sense el 03, queden buits. La criden `services._create` i
  `duplicate` després de desar-la, perquè el 03 ja hi hagi copiat el material típic.
- `set_material_cost(activity, cents, by=…, note=…)`: qui té AC23 el canvia; si difereix de
  l'estàndard, la nota és obligatòria. El canvi va al registre amb el valor anterior. És una
  previsió: no crea cap càrrec ni canvia cap import que pagui un participant.
- **Si el material canvia després** (P-1072 C, decisió 130), el cost no es mou sol. El 03 ho apunta
  amb `mark_outdated`; `new_cost` diu què costaria ara, i la fitxa n'avisa. L'avís se'n va amb
  `recalculate` (AC23, amb la xifra que s'ha confirmat) o amb una correcció a mà.
- **Si canvien les dates o el lloc** (P-1231 B, decisió 131) i això mou el cost estàndard, el mateix
  avís i el mateix botó; ho apunta `services.update_activity` a `material_cost_moved`.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from apps.core import audit

from . import extensions, permissions, states
from .models import Activity

MATERIAL_COST_CHANGED = "activities.activity.material_cost_changed"
SAVED = (
    "material_cost_cents",
    "standard_material_cost_cents",
    "material_cost_note",
    "material_cost_outdated",
    "material_cost_moved",
)


def copy_standard(activity) -> Activity:
    standard = extensions.standard_material_cost(activity)
    if standard is not None:
        Activity.objects.filter(pk=activity.pk).update(
            standard_material_cost_cents=standard, material_cost_cents=standard
        )
        activity.standard_material_cost_cents = activity.material_cost_cents = standard
    return activity


def mark_outdated(activity_ids) -> None:
    """La llista de material d'aquestes activitats ha canviat. Ho crida el 03."""
    Activity.objects.filter(pk__in=activity_ids).update(material_cost_outdated=True)


def new_cost(activity) -> int | None:
    """El cost que sortiria ara, si el material, les dates o el lloc han canviat i no és el que hi
    ha; si no, `None`."""
    outdated = activity.material_cost_outdated or activity.material_cost_moved
    if not outdated or not states.is_editable(activity):
        return None
    cost = extensions.standard_material_cost(activity)
    return None if cost == activity.material_cost_cents else cost


@transaction.atomic
def recalculate(activity, confirmed, *, by, request=None) -> Activity:
    """El cost previst i l'estàndard passen a ser els d'ara. `confirmed` és la xifra
    que ha vist qui ho confirma: si mentrestant ha canviat, no es desa res."""
    permissions.require(by, permissions.MATERIAL_COST, activity, request=request)
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    cost = new_cost(locked)
    if cost is None or cost != confirmed:
        raise ValidationError(_("El cost ha tornat a canviar. Mira'l i torna-ho a provar."))
    locked.standard_material_cost_cents = cost
    reason = _("Recalculat amb el material, les dates i el lloc d'ara")
    return _save(activity, locked, cost, "", reason, by=by, request=request)


@transaction.atomic
def set_material_cost(activity, cents, *, by, note="", request=None) -> Activity:
    # AC23: el responsable de cursos i sortides, només les seves activitats.
    permissions.require(by, permissions.MATERIAL_COST, activity, request=request)
    if isinstance(cents, bool) or not isinstance(cents, int) or cents < 0:
        raise ValidationError(_("El cost de material ha de ser un enter de cèntims, zero o més."))
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    if not states.is_editable(locked):
        raise ValidationError(_("Una activitat feta o cancel·lada no es canvia."))
    note = (note or "").strip()
    standard = locked.standard_material_cost_cents
    if standard is not None and cents != standard and not note:
        raise ValidationError(_("Cal dir per què el cost de material difereix de l'estàndard."))
    return _save(activity, locked, cents, note, note, by=by, request=request)


def _save(activity, locked, cents, note, reason, *, by, request) -> Activity:
    old = locked.material_cost_cents
    locked.material_cost_cents, locked.material_cost_note = cents, note
    locked.material_cost_outdated = locked.material_cost_moved = False
    locked.save(update_fields=[*SAVED, "updated_at"])
    audit.record(
        MATERIAL_COST_CHANGED,
        actor=by,
        target=locked,
        field="material_cost_cents",
        old=old,
        new=cents,
        reason=reason,
        request=request,
    )
    for name in SAVED:
        setattr(activity, name, getattr(locked, name))
    return activity
