"""El participant canvia el material que va demanar, des de la seva inscripció (ENC-150, criteri 3).
Àrea personal: la inscripció és sempre una de la persona del compte (si no, «no trobat») i mai una
de convidat. La peça i les comprovacions són les d'inscriure's (`material_choice`), i el servei
(`need_changes`) ho torna a comprovar tot."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities.models import Enrolment
from apps.activities.views import material_choice, see_other

from . import need_changes, needs

PAGE = "activities:mine"
PREFIX = material_choice.PREFIX


def _form(lines, data) -> forms.Form:
    form = forms.Form(data)
    form.fields = {f"{PREFIX}{name}": field for name, field in needs.fields_for(lines).items()}
    return form


def _saved(found) -> dict:
    data = {}
    for pk, need in found.items():
        data[f"{PREFIX}need_{pk}"] = needs.OWN if need.brings_own else needs.NEED
        data[f"{PREFIX}want_{pk}"] = "" if need.brings_own else "1"
        data[f"{PREFIX}size_{pk}"] = need.size
        data[f"{PREFIX}litres_{pk}"] = "" if need.litres is None else str(need.litres)
    return data


@never_cache
@require_http_methods(["GET", "POST"])
def change_needs_view(request, pk):
    row = get_object_or_404(Enrolment.objects.select_related("activity"), pk=pk)
    if not need_changes.is_holder(request.user, row):
        raise Http404
    if row.status not in Enrolment.LIVE:
        messages.error(request, need_changes.ENDED)
        return see_other(PAGE)
    lines = needs.asked(row.activity)
    why_not = need_changes.why_not(row)
    can_change = bool(lines) and not why_not
    found = need_changes.current(row, lines)
    seen, raw, error = need_changes.state(found), _saved(found), ""
    sent = request.method == "POST" and can_change
    if sent and request.POST.get("vist") != seen:
        sent, error = False, need_changes.MOVED
    if sent:
        raw = material_choice.posted(_form(lines, None).fields, request.POST)
    form = _form(lines, raw)
    material = material_choice.rows(form, speaking=True)
    if not sent:  # el que ja hi ha desat no és cap error de qui obre la pàgina
        for line in (*material["obligatori"], *material["opcional"]):
            line["error"] = ""
    elif material_choice.is_stale(form.fields, raw):
        error = need_changes.MOVED
    elif material_choice.has_errors(material):
        error = _("Revisa el material: falta alguna resposta o n'hi ha una d'errònia.")
    else:
        data = {name.removeprefix(PREFIX): value for name, value in form.cleaned_data.items()}
        try:
            changed = need_changes.change_own(
                row, data, by=request.user, seen=seen, request=request
            )
        except ValidationError as wrong:
            error = " ".join(wrong.messages)
        else:
            if changed:
                messages.success(request, _("El material que demanes queda desat."))
            else:
                messages.info(request, need_changes.NOTHING)
            return see_other(PAGE)
    material["error"] = error
    context = {
        "activity": row.activity,
        "material": material,
        "seen": seen,
        "can_change": can_change,
        "why_not": why_not,
        "asks": bool(lines),
        "last_day": need_changes.last_day(row.activity),
        "assigned": sorted({r.equipment_type.name for r in need_changes.assigned(row)}),
        "ask_the_club": need_changes.ask_the_club(),
    }
    return render(request, "equipment/needs_change.html", context)
