"""El material d'una activitat concreta (ENC-036; T-M03-06; RN-M03-17; MT5). En crear-la, copia la
llista per defecte (`views_lists`); després té les seves línies. Sense MT5, «no trobat»; els serveis
de `typical` ho tornen a comprovar i deixen el registre amb el valor anterior."""

from django import forms
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities import states, traits
from apps.activities.models import Activity
from apps.activities.permissions import MANAGE
from apps.core.permissions import has_perm, require_perm

from . import typical
from .access import TYPICAL, allowed
from .line_form import LinesForm, saved
from .models import ActivityTypicalEquipment, EquipmentList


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


class ActivityLinesForm(LinesForm):
    """Les línies de l'activitat i, si es vol, una altra llista sencera."""

    llista_nova = forms.ModelChoiceField(
        EquipmentList.objects.filter(active=True), required=False, empty_label=gettext_lazy("Cap"),
        label=gettext_lazy("Afegeix-hi una altra llista"),
        help_text=gettext_lazy(
            "Se'n copien les línies. Un material que ja hi és no es repeteix: queda obligatori si "
            "ho és en alguna de les dues, amb la quantitat més gran."
        ),
    )  # fmt: skip


@never_cache
@require_http_methods(["GET", "POST"])
def activity_typical_view(request, pk):
    activity = get_object_or_404(
        Activity.objects.select_related("catalogue_entry", "outing_type"), pk=pk
    )
    post = request.POST if request.method == "POST" else None
    require_perm(request, TYPICAL, activity, write=post is not None)
    with transaction.atomic():
        if post is not None:  # abans de llegir les línies: el que es compara és el que es desa
            Activity.objects.select_for_update().get(pk=activity.pk)
        lines = typical.activity_lines(activity)
        form = ActivityLinesForm(post, request=request, lines=lines)

        def save():
            typical.set_activity_lines(activity, form.changes(), by=request.user)
            if chosen := form.cleaned_data["llista_nova"]:
                typical.add_list(activity, chosen, by=request.user)

        done = saved(form, save)
    if done:
        messages.success(request, _("Material de l'activitat desat."))
        response = redirect("administration:equipment_activity_typical", activity.pk)
        response.status_code = 303
        return response
    editable = states.is_editable(activity)
    context = {
        "activity": activity,
        "form": form,
        "has_lines": bool(lines),
        "not_editable": "" if editable else typical.NOT_EDITABLE,
        "can_edit": editable and allowed(request.user, TYPICAL, activity),
        "activity_link": has_perm(request.user, MANAGE, activity),
    }
    return render(request, "equipment/typical_activity.html", context)
