"""«Finances per àmbit» (ENC-166 a; Gastos; MG8): ingressos, costos i benefici d'un període per
departament, tipus d'activitat, subtipus, projecte o activitat, i la suma dels àmbits encesos.
Només lectura; sense MG8, «no trobat». Cap dada de cap persona.

Els filtres i la tria van a l'adreça. Sense `tria`, tots els àmbits són encesos; amb `tria`, només
els de `ambit`: un àmbit que ha aparegut després surt a la taula, apagat."""

from urllib.parse import urlencode

from django import forms
from django.shortcuts import render
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.core.charges import euros
from apps.core.permissions import require_perm

from . import scopes
from .report_views import REPORTS, ReportForm

DIMENSION_LABELS = {
    "department": gettext_lazy("Departament"),
    "kind": gettext_lazy("Tipus d'activitat"),
    "subtype": gettext_lazy("Subtipus"),
    "project": gettext_lazy("Projecte"),
    "activity": gettext_lazy("Curs o activitat"),
}


class ScopesForm(ReportForm):
    agrupacio = forms.ChoiceField(
        label=gettext_lazy("Reparteix per"),
        choices=[(d, DIMENSION_LABELS[d]) for d in scopes.DIMENSIONS],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["departament"].required = False
        self.fields["departament"].empty_label = gettext_lazy("Tots")


def _amounts(row) -> dict:
    return {
        "income": euros(row.income_cents),
        "costs": euros(row.costs_cents),
        "adjustments": euros(row.adjustments_cents),
        "result": euros(row.result_cents),
        "negative": row.result_cents < 0,
    }


@never_cache
@require_GET
def scopes_view(request):
    require_perm(request, REPORTS)
    form = ScopesForm(request.GET or None)
    context = {"form": form}
    if form.is_valid():
        data = form.cleaned_data
        found = scopes.scopes(
            data["agrupacio"], data["des_de"], data["fins_a"], data["departament"]
        )
        chosen = set(request.GET.getlist("ambit")) if "tria" in request.GET else None
        filters = [(name, form.data.get(name, "")) for name in form.fields]
        on = [scope for scope in found if chosen is None or scope.key in chosen]
        total = scopes.Scope(
            "", "", sum(s.income_cents for s in on), sum(s.costs_cents for s in on),
            sum(s.adjustments_cents for s in on),
        )  # fmt: skip
        context.update(
            rows=[
                {
                    "key": scope.key,
                    "name": scope.name,
                    "on": scope in on,
                    "only": "?" + urlencode([*filters, ("tria", "1"), ("ambit", scope.key)]),
                    **_amounts(scope),
                }
                for scope in found
            ],
            total=_amounts(total),
            on_count=len(on),
            filters=filters,
            everything="?" + urlencode(filters) if len(on) < len(found) else "",
            dimension=DIMENSION_LABELS[data["agrupacio"]],
            # L'anell només dibuixa costos positius: si algun és negatiu, no sumaria el total.
            ring=[(s.name, s.costs_cents) for s in on]
            if all(s.costs_cents >= 0 for s in on)
            else [],
        )
    return render(request, "margins/scopes.html", context)
