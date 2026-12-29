"""Material típic per fitxa del catàleg o tipus de sortida (ENC-022 b) i d'una activitat concreta
(ENC-036) (T-M03-06; RN-M03-17; MT5). La plantilla és el que fa servir cada participant: una
activitat nova la copia i la inscripció en pregunta el material (C-81). Una activitat amb llista
pròpia no canvia amb la plantilla; sense, la segueix. Sense MT5, «no trobat»; els serveis de
`typical` ho tornen a comprovar i deixen el registre amb el valor anterior."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities import states, traits
from apps.activities.models import Activity, OutingType, TrainingCatalogueEntry
from apps.activities.permissions import MANAGE
from apps.core.permissions import has_perm, require_perm

from . import typical
from .access import TYPICAL, allowed
from .models import ActivityTypicalEquipment, EquipmentType, TypicalEquipmentTemplate

OWNERS = {
    "fitxa": ("catalogue_entry", TrainingCatalogueEntry),
    "sortida": ("outing_type", OutingType),
}


def _see(request) -> bool:
    """MT5 per veure; torna si també el pot editar."""
    require_perm(request, TYPICAL)
    return allowed(request.user, TYPICAL)


def _lines(owner_field) -> dict:
    """Les línies de cada plantilla, per id de la fitxa o del tipus de sortida."""
    by_owner = {}
    lines = TypicalEquipmentTemplate.objects.filter(**{f"{owner_field}__isnull": False})
    for line in lines.select_related("equipment_type").order_by("equipment_type__name"):
        by_owner.setdefault(getattr(line, f"{owner_field}_id"), []).append(line)
    return by_owner


def _activity_rows() -> list[dict]:
    """Les activitats que encara es poden canviar i no han passat, amb la seva llista o, si no en
    tenen, la de la plantilla (com `typical.lines_for`, sense una consulta per activitat)."""
    activities = Activity.objects.filter(
        traits.having("is_diving"),
        status__in=states.EDITABLE_STATUSES,
        ends_on__gte=timezone.localdate(),
    ).order_by("starts_on", "title")
    own = {}
    lines = ActivityTypicalEquipment.objects.filter(activity__in=activities)
    for line in lines.select_related("equipment_type").order_by("equipment_type__name"):
        own.setdefault(line.activity_id, []).append(line)
    by_entry, by_type = _lines("catalogue_entry"), _lines("outing_type")
    return [
        {
            "activity": a,
            "own": a.pk in own,
            "lines": own.get(a.pk)
            or by_entry.get(a.catalogue_entry_id)
            or by_type.get(a.outing_type_id, []),
        }
        for a in activities
    ]


@never_cache
@require_http_methods(["GET"])
def typical_view(request):
    _see(request)
    groups = []
    for kind, (owner_field, model) in OWNERS.items():
        lines = _lines(owner_field)
        owners = model.objects.filter(active=True)
        if model is OutingType:  # sense busseig, cap material (RN-M02-70)
            owners = owners.filter(is_diving=True)
        rows = [{"owner": o, "lines": lines.get(o.pk, [])} for o in owners]
        groups.append({"kind": kind, "rows": rows})
    context = {"groups": groups, "activities": _activity_rows()}
    return render(request, "equipment/typical.html", context)


class TemplateForm(forms.Form):
    """Una quantitat per participant per a cada tipus actiu o ja a la llista; 0 o buit, cap."""

    def __init__(self, *args, current, **kwargs):
        super().__init__(*args, **kwargs)
        for kind in EquipmentType.objects.filter(Q(active=True) | Q(pk__in=current)):
            field = forms.IntegerField(
                label=kind.name, required=False, min_value=0, max_value=100,
                initial=current.get(kind.pk, 0),
                help_text="" if kind.active else _(
                    "Tipus desactivat: no es demana a les inscripcions noves. Per treure'l, "
                    "posa-hi un zero."
                ),
            )  # fmt: skip
            field.kind = kind
            self.fields[f"tipus_{kind.pk}"] = field


@never_cache
@require_http_methods(["GET", "POST"])
def typical_owner_view(request, owner, owner_id):
    can_edit = _see(request)
    if owner not in OWNERS:
        raise Http404
    owner_field, model = OWNERS[owner]
    target = get_object_or_404(model, pk=owner_id)
    current = {
        line.equipment_type_id: line.quantity_per_participant
        for line in TypicalEquipmentTemplate.objects.filter(**{owner_field: target})
    }
    post = request.POST if request.method == "POST" else None
    if post is not None and not can_edit:
        raise Http404
    form = TemplateForm(post, current=current)
    if post is not None and form.is_valid():
        try:
            with transaction.atomic():  # tota la plantilla o res
                for name, quantity in form.cleaned_data.items():
                    kind = form.fields[name].kind
                    if (quantity or 0) != current.get(kind.pk, 0):  # només els canvis
                        typical.set_template_line(
                            kind, quantity or 0, by=request.user, **{owner_field: target}
                        )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Material típic desat. Les activitats noves el copiaran."))
            response = redirect("administration:equipment_typical_owner", owner, target.pk)
            response.status_code = 303
            return response
    context = {"owner": owner, "target": target, "form": form, "can_edit": can_edit}
    return render(request, "equipment/typical_owner.html", context)


@never_cache
@require_http_methods(["GET", "POST"])
def activity_typical_view(request, pk):
    """La llista d'una activitat concreta (ENC-036). Sense llista pròpia, el formulari surt amb la
    plantilla i desar-lo la copia a l'activitat."""
    activity = get_object_or_404(
        Activity.objects.select_related("catalogue_entry", "outing_type"), pk=pk
    )
    post = request.POST if request.method == "POST" else None
    require_perm(request, TYPICAL, activity, write=post is not None)
    current = {kind.pk: quantity for kind, quantity in typical.lines_for(activity)}
    form = TemplateForm(post, current=current)
    if form.is_valid():
        quantities = {form.fields[n].kind: q or 0 for n, q in form.cleaned_data.items()}
        try:
            typical.set_activity_lines(activity, quantities, by=request.user)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Material típic de l'activitat desat."))
            response = redirect("administration:equipment_activity_typical", activity.pk)
            response.status_code = 303
            return response
    editable = states.is_editable(activity)
    context = {
        "activity": activity,
        "form": form,
        "own": ActivityTypicalEquipment.objects.filter(activity=activity).exists(),
        "template_owner": activity.catalogue_entry or activity.outing_type,
        "has_lines": bool(current),
        "not_editable": "" if editable else typical.NOT_EDITABLE,
        "can_edit": editable and allowed(request.user, TYPICAL, activity),
        "activity_link": has_perm(request.user, MANAGE, activity),
    }
    return render(request, "equipment/typical_activity.html", context)
