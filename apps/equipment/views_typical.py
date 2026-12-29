"""La llista de material per defecte de cada fitxa del catàleg o tipus d'activitat (ENC-022 b,
ENC-148) i el material d'una activitat concreta (ENC-036) (T-M03-06; RN-M03-17; MT5). En crear-la,
l'activitat copia la llista per defecte; després té les seves línies. Sense MT5, «no trobat»; els
serveis de `lists` i de `typical` ho tornen a comprovar i deixen el registre amb el valor
anterior."""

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

from . import lists, typical
from .access import TYPICAL, allowed
from .models import ActivityTypicalEquipment, EquipmentListDefault, EquipmentType

OWNERS = {
    "fitxa": ("catalogue_entry", TrainingCatalogueEntry),
    "sortida": ("outing_type", OutingType),
}


def _see(request) -> bool:
    """MT5 per veure; torna si també el pot editar."""
    require_perm(request, TYPICAL)
    return allowed(request.user, TYPICAL)


def activity_rows() -> list[dict]:
    """Les activitats que encara es poden canviar i no han passat, amb les seves línies (com
    `typical.activity_lines`, sense una consulta per activitat)."""
    activities = Activity.objects.filter(
        traits.having("is_diving"),
        status__in=states.EDITABLE_STATUSES,
        ends_on__gte=timezone.localdate(),
    ).order_by("starts_on", "title")
    own = {}
    lines = ActivityTypicalEquipment.objects.filter(activity__in=activities)
    for line in lines.select_related("equipment_type").order_by("equipment_type__name"):
        own.setdefault(line.activity_id, []).append(line)
    return [{"activity": a, "lines": own.get(a.pk, [])} for a in activities]


@never_cache
@require_http_methods(["GET"])
def typical_view(request):
    _see(request)
    lines, groups = lists.every_line(), []
    for kind, (owner_field, model) in OWNERS.items():
        defaults = dict(
            EquipmentListDefault.objects.exclude(**{owner_field: None}).values_list(
                f"{owner_field}_id", "equipment_list_id"
            )
        )
        owners = model.objects.filter(active=True)
        if model is OutingType:  # sense busseig, cap material (RN-M02-70)
            owners = owners.filter(is_diving=True)
        rows = [{"owner": o, "lines": lines.get(defaults.get(o.pk), [])} for o in owners]
        groups.append({"kind": kind, "rows": rows})
    context = {"groups": groups, "activities": activity_rows()}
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


@transaction.atomic
def _save_default(target, owner, form, current, *, by) -> None:
    """Només els canvis. Si encara no té llista per defecte, se'n fa una amb el seu nom."""
    default = EquipmentListDefault.objects.filter(**owner).first()
    changes = {
        form.fields[name].kind: quantity or 0
        for name, quantity in form.cleaned_data.items()
        if (quantity or 0) != current.get(form.fields[name].kind.pk, 0)
    }
    if not changes:
        return
    if default is None:
        lists.set_default(lists.create_list(target.name, by=by), by=by, **owner)
        default = EquipmentListDefault.objects.get(**owner)
    required = {x.equipment_type: x.is_required for x in lists.default_lines(**owner)}
    for kind, quantity in changes.items():
        lists.set_line(
            default.equipment_list, kind, quantity, by=by, is_required=required.get(kind, True)
        )


@never_cache
@require_http_methods(["GET", "POST"])
def typical_owner_view(request, owner, owner_id):
    can_edit = _see(request)
    if owner not in OWNERS:
        raise Http404
    owner_field, model = OWNERS[owner]
    target = get_object_or_404(model, pk=owner_id)
    current = {
        line.equipment_type.pk: line.quantity_per_participant
        for line in lists.default_lines(**{owner_field: target})
    }
    post = request.POST if request.method == "POST" else None
    if post is not None and not can_edit:
        raise Http404
    form = TemplateForm(post, current=current)
    if post is not None and form.is_valid():
        try:
            _save_default(target, {owner_field: target}, form, current, by=request.user)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Material desat. Les activitats noves el copiaran."))
            response = redirect("administration:equipment_typical_owner", owner, target.pk)
            response.status_code = 303
            return response
    context = {"owner": owner, "target": target, "form": form, "can_edit": can_edit}
    return render(request, "equipment/typical_owner.html", context)


@never_cache
@require_http_methods(["GET", "POST"])
def activity_typical_view(request, pk):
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
            messages.success(request, _("Material de l'activitat desat."))
            response = redirect("administration:equipment_activity_typical", activity.pk)
            response.status_code = 303
            return response
    editable = states.is_editable(activity)
    context = {
        "activity": activity,
        "form": form,
        "has_lines": bool(current),
        "not_editable": "" if editable else typical.NOT_EDITABLE,
        "can_edit": editable and allowed(request.user, TYPICAL, activity),
        "activity_link": has_perm(request.user, MANAGE, activity),
    }
    return render(request, "equipment/typical_activity.html", context)
