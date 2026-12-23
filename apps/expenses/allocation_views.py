"""«Reparteix entre activitats» (ENC-009 c; D-16; P-M09-B; MG3), des de la fitxa d'una despesa.

1. El tresorer tria les activitats i el criteri (per participants, a parts iguals o a mà).
2. El sistema proposa els imports (`allocation.propose`; a mà, la proposta a parts iguals) i el
   tresorer els confirma o els corregeix. Si els corregeix, el repartiment queda «a mà».
3. El servei (`allocation.allocate`) torna a comprovar el permís, l'estat i que la suma no passi
   de l'import (CA-M09-06); el que no es reparteix queda al departament de la despesa.

Sense MG3 amb edició, «no trobat»."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities.models import Activity
from apps.core.charges import euros
from apps.core.permissions import require_perm
from apps.margins.models import MarginSnapshot
from apps.margins.periods import reopened_activities

from . import allocation
from .models import Expense, ExpenseAllocation
from .views import _cents, _euros, _euros_of

M = ExpenseAllocation.Method
S = Activity.Status
# Les que poden rebre una despesa: ni esborranys ni amb el marge congelat, excepte mentre el seu
# període és reobert (RN-M09-16). Una cancel·lada, sí: la factura de cancel·lació del centre
# (RN-M09-32).
OPEN_TO_COSTS = (S.OPEN, S.REGISTRATION_CLOSED, S.IN_PROGRESS, S.DONE, S.CANCELLED)
# shortcut: totes les obertes a costos, la més recent primer; quan n'hi hagi centenars, cal un
# filtre per dates.
OPEN_ACTIVITIES = Activity.objects.filter(
    Q(status__in=OPEN_TO_COSTS) & ~Q(pk__in=MarginSnapshot.objects.values("activity"))
    | Q(pk__in=reopened_activities())
).order_by("-starts_on", "-pk")


class ChooseForm(forms.Form):
    activitats = forms.ModelMultipleChoiceField(
        label=gettext_lazy("Activitats"),
        queryset=OPEN_ACTIVITIES,
        widget=forms.CheckboxSelectMultiple,
    )
    criteri = forms.ChoiceField(
        label=gettext_lazy("Criteri"), choices=M.choices, widget=forms.RadioSelect
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Dues sortides poden tenir el mateix títol: la data les distingeix.
        self.fields["activitats"].label_from_instance = _label


def _label(activity) -> str:
    what = f"{activity.starts_on:%d/%m/%Y}"
    if activity.status == S.CANCELLED:
        what = _("%(day)s, cancel·lada") % {"day": what}
    return f"{activity.title} ({what})"


def _amounts_form(activities, data=None, initial=None):
    form = forms.Form(data, initial=initial)
    for activity in activities:
        form.fields[f"import-{activity.pk}"] = _euros(f"{_label(activity)}, €")
    return form


def _proposal(expense, activities, method) -> dict:
    """Cèntims per activitat: la proposta del sistema; a mà, la de parts iguals per començar."""
    return allocation.propose(expense, activities, M.EQUAL if method == M.MANUAL else method)


def _save(request, expense, activities, method, amounts_form) -> bool:
    typed = {a: _cents(amounts_form.cleaned_data[f"import-{a.pk}"]) for a in activities}
    try:
        if method != M.MANUAL and typed == _proposal(expense, activities, method):
            allocation.allocate(expense, activities, method, by=request.user)
        else:
            allocation.allocate(expense, activities, M.MANUAL, by=request.user, amounts=typed)
    except ValidationError as error:
        amounts_form.add_error(None, error)
        return False
    return True


@never_cache
@require_http_methods(["GET", "POST"])
def allocate_view(request, pk):
    require_perm(request, allocation.ALLOCATE, write=True)
    expense = get_object_or_404(Expense.objects.select_related("department"), pk=pk)
    data = request.POST if request.method == "POST" else request.GET
    choose = ChooseForm(data if "criteri" in data else None)
    amounts_form = None
    if choose.is_valid():
        activities = list(choose.cleaned_data["activitats"])
        method = choose.cleaned_data["criteri"]
        if request.method == "POST":
            amounts_form = _amounts_form(activities, request.POST)
            if amounts_form.is_valid() and _save(request, expense, activities, method,
                                                 amounts_form):  # fmt: skip
                messages.success(request, _("Repartiment desat."))
                response = redirect("administration:expense", expense.pk)
                response.status_code = 303  # tornar enrere no torna a enviar el formulari
                return response
        else:
            try:
                proposal = _proposal(expense, activities, method)
            except ValidationError as error:
                choose.add_error(None, error)
            else:
                initial = {f"import-{a.pk}": _euros_of(c) for a, c in proposal.items()}
                amounts_form = _amounts_form(activities, initial=initial)
    current = ExpenseAllocation.objects.filter(expense=expense).select_related("activity")
    context = {
        "expense": expense,
        "amount": euros(expense.amount_cents),
        "current": current,
        "choose": choose,
        "amounts_form": amounts_form,
    }
    return render(request, "expenses/allocate.html", context)
