"""Centre habitual d'un lloc i proposta de centre (T-M03-26; RN-M03-23 i 24; CA-M03-23).

El bloc del formulari del lloc es registra al 02 (`extensions.register_place_section`) des del
`ready()` del 03; el formulari que el mostra és de la T-M02-39. Qui té el permís de centres (MT8)
hi pot crear un centre nou al moment i deixar-lo com a habitual (R18-05; RN-M02-63)."""

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils.translation import gettext_lazy as _

from apps.core import audit
from apps.core.permissions import has_perm

from . import centres
from .models import DiveCentre, PlaceUsualCentre

PLACES = "activities.places.manage"  # AC22
USUAL_CENTRE_CHANGED = "equipment.usual_centre_changed"


@transaction.atomic
def set_usual_centre(place, centre, *, by) -> PlaceUsualCentre | None:
    """Tria (o treu, amb `None`) el centre habitual del lloc. Només centres actius (RN-M03-23)."""
    if not has_perm(by, PLACES, write=True):
        raise Http404
    if centre is not None and not centre.active:
        raise ValidationError(_("Només es pot triar un centre actiu."))
    current = PlaceUsualCentre.objects.select_for_update().filter(place=place).first()
    old = current.centre.name if current else None
    if centre is None:
        if current is not None:
            current.delete()
        result = None
    else:
        result = current or PlaceUsualCentre(place=place)
        result.centre, result.changed_by = centre, by
        result.save()
    audit.record(
        USUAL_CENTRE_CHANGED,
        actor=by,
        target=place,
        field="usual_centre",
        old=old,
        new=centre.name if centre else None,
    )
    return result


def usual_centre(place):
    row = PlaceUsualCentre.objects.select_related("centre").filter(place=place).first()
    return row.centre if row else None


def usual_centre_inactive(place) -> bool:
    """RN-M03-23: el lloc conserva un centre desactivat i surt marcat fins que es canvia."""
    centre = usual_centre(place)
    return centre is not None and not centre.active


def proposed_centre(place):
    """RN-M03-24 (CA-M03-23): el centre que es proposa en llogar material, si és actiu."""
    centre = usual_centre(place) if place is not None else None
    return centre if centre is not None and centre.active else None


def proposed_centre_for(activity, session=None):
    """RN-M03-24: el centre habitual del lloc de la sessió (si en té) o del de l'activitat, si és
    actiu. Un centre habitual desactivat no deixa proposar el de l'activitat (CA-M03-23)."""
    for place in (getattr(session, "place", None), activity.place):
        centre = usual_centre(place) if place is not None else None
        if centre is not None:
            return centre if centre.active else None
    return None


def section_fields(place, viewer) -> dict:
    """Camps del bloc al formulari del lloc: només per a qui té AC22 per editar. El centre nou
    només surt amb el permís de centres (MT8): sense, el camp no hi és i el servidor l'ignora."""
    if not has_perm(viewer, PLACES, write=True):
        return {}
    fields = {
        "usual_centre": forms.ModelChoiceField(
            queryset=DiveCentre.objects.filter(active=True),
            required=False,
            initial=usual_centre(place) if place is not None else None,
            label=_("Centre habitual"),
        )
    }
    if centres.allowed(viewer):
        fields["new_centre"] = forms.CharField(
            required=False,
            max_length=120,
            label=_("O crea un centre de busseig nou"),
            help_text=_("Nom del centre. Queda com a habitual d'aquest lloc."),
        )
    return fields


def section_save(place, data, by) -> None:
    centre, name = data.get("usual_centre"), (data.get("new_centre") or "").strip()
    if name:
        if centre is not None and centre != usual_centre(place):
            raise ValidationError(_("Tria un centre habitual o escriu-ne un de nou, no tots dos."))
        centre = centres.create_centre(by=by, name=name)
    if centre != usual_centre(place):
        set_usual_centre(place, centre, by=by)
