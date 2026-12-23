"""«Informe per departament» (ENC-009 d; D-23; P-M09-E; MG8): el tresorer o la junta tria el
departament, el període i l'agrupació (activitat, subtipus o projecte) i en veu els marges de les
activitats tancades, els ajustos posteriors (CA-M09-11 i 25), les despeses sense activitat, els
ajuts en una línia pròpia, els altres ingressos i el total. El CSV és el de `reports.to_csv`: en
cèntims i protegit contra fórmules (CA-M09-20). Només lectura; sense MG8, «no trobat». Agrupat per
activitat, cada nom porta al seu marge."""

from django import forms
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.core.charges import euros
from apps.core.models import Department
from apps.core.permissions import has_perm, request_permissions, require_perm

from . import reports, views

REPORTS = "expenses.reports"  # MG8
GROUP_LABELS = {
    "activity": gettext_lazy("Per activitat"),
    "subtype": gettext_lazy("Per subtipus"),
    "project": gettext_lazy("Per projecte"),
}


def _date(label):
    return forms.DateField(label=label, widget=forms.DateInput(attrs={"type": "date"}))


class ReportForm(forms.Form):
    departament = forms.ModelChoiceField(
        label=gettext_lazy("Departament"),
        queryset=Department.objects.order_by("name"),
        empty_label=gettext_lazy("Tria un departament"),
    )
    des_de = _date(gettext_lazy("Des del"))
    fins_a = _date(gettext_lazy("Fins al"))
    agrupacio = forms.ChoiceField(
        label=gettext_lazy("Agrupa els marges"),
        choices=[(g, GROUP_LABELS[g]) for g in reports.GROUPS],
    )

    def clean(self):
        data = super().clean()
        if data.get("des_de") and data.get("fins_a") and data["des_de"] > data["fins_a"]:
            raise forms.ValidationError(_("La data final no pot ser anterior a la inicial."))
        return data


def _margin_url(request, activity):
    """ENC-045: el marge d'una activitat, només a qui el pot veure (MG6, amb el seu abast)."""
    perms = request_permissions(request)
    if activity is None or not has_perm(request.user, views.VIEW, activity, permissions=perms):
        return None
    return reverse(views.PAGE, args=[activity.pk])


@never_cache
@require_GET
def report_view(request):
    require_perm(request, REPORTS)
    form = ReportForm(request.GET or None)
    report = None
    if form.is_valid():
        data = form.cleaned_data
        report = reports.department_report(
            data["departament"], data["des_de"], data["fins_a"], data["agrupacio"]
        )
        if request.GET.get("format") == "csv":
            response = HttpResponse(reports.to_csv(report), content_type="text/csv; charset=utf-8")
            name = f"informe-departament-{data['departament'].pk}-{data['des_de']}-{data['fins_a']}"
            response["Content-Disposition"] = f'attachment; filename="{name}.csv"'
            return response
    context = {"form": form, "report": report}
    if report is not None:
        context.update(
            margins=[
                (name, euros(c), _margin_url(request, report.activities.get(name)))
                for name, c in report.activity_margins_cents.items()
            ],
            totals=[
                (_("Suma dels marges"), euros(report.margins_total_cents)),
                (_("Ajustos posteriors"), euros(report.later_adjustments_cents)),
                (_("Despeses sense activitat"), euros(-report.expenses_without_activity_cents)),
                (_("Ajuts"), euros(report.grants_cents)),
                (_("Altres ingressos sense activitat"), euros(report.other_income_cents)),
            ],
            total=euros(report.total_cents),
            csv_query=request.GET.urlencode() + "&format=csv",
        )
    return render(request, "margins/report.html", context)
