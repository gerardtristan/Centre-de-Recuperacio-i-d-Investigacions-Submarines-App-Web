"""El material d'una activitat concreta (ENC-036; T-M03-06; RN-M03-17; MT5). En crear-la, copia la
llista per defecte (`views_lists`); després té les seves línies. Sense MT5, «no trobat»; els serveis
de `typical` ho tornen a comprovar i deixen el registre amb el valor anterior."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities import states, traits
from apps.activities.models import Activity
from apps.activities.permissions import MANAGE
from apps.core.permissions import has_perm, require_perm

from . import typical
from .access import TYPICAL, allowed
from .models import ActivityTypicalEquipment, EquipmentType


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
