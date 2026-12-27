"""«Hores de voluntariat» (ENC-009 e; D-22; RN-M09-21; MG13): la llista i el formulari. Per funció,
mai per persona, i sense valor en euros. El servei (`volunteering.record_volunteer_hours`) torna a
comprovar el permís i els límits. Sense MG13, «no trobat»."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.models import Department
from apps.core.permissions import has_perm, request_permissions, require_perm
from apps.core.quick_add import DEPARTMENT, offer

from . import volunteering
from .models import VolunteerHours


class VolunteerHoursForm(forms.Form):
    date = forms.DateField(
        label=gettext_lazy("Data"),
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    hours = forms.DecimalField(
        label=gettext_lazy("Hores"), min_value=0, max_digits=5, decimal_places=2, localize=True
    )
    role_label = forms.CharField(
        label=gettext_lazy("Funció"),
        max_length=80,
        help_text=gettext_lazy("Per exemple, «patró» o «instructor»: la funció, mai el nom."),
    )
    department = forms.ModelChoiceField(
        label=gettext_lazy("Departament"),
        queryset=Department.objects.filter(active=True).order_by("name"),
        empty_label=gettext_lazy("Tria un departament"),
    )
    description = forms.CharField(
        label=gettext_lazy("Descripció, si cal"),
        max_length=200,
        required=False,
        help_text=gettext_lazy("Sense noms de persones."),
    )


@never_cache
@require_http_methods(["GET", "POST"])
def volunteer_hours_view(request):
    perms = request_permissions(request)
    require_perm(request, volunteering.VOLUNTEERING)
    can_record = has_perm(request.user, volunteering.VOLUNTEERING, write=True, permissions=perms)
    if request.method == "POST" and not can_record:
        raise Http404
    form = VolunteerHoursForm(request.POST or None, initial={"date": timezone.localdate()})
    offer(request, form, department=DEPARTMENT)
    if request.method == "POST" and form.is_valid():
        try:
            volunteering.record_volunteer_hours(by=request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Hores registrades."))
            response = redirect("administration:volunteer_hours")
            response.status_code = 303  # tornar enrere no torna a enviar el formulari
            return response
    # shortcut: sense paginació; quan n'hi hagi uns quants centenars, cal paginar-la.
    entries = VolunteerHours.objects.select_related("department").order_by("-date", "-pk")
    context = {
        "entries": entries,
        "total": entries.aggregate(total=Sum("hours"))["total"] or 0,
        "form": form if can_record else None,
    }
    return render(request, "expenses/volunteer_hours.html", context)
