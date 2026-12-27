"""«Altres ingressos» (ENC-009 b; D-21; P-M09-C; MG4): la llista dels ingressos que no són un
càrrec i el formulari per registrar-ne un de patrocini, de donatiu o d'un altre tipus. El servei
(`income.record_other_income`) torna a comprovar el permís i crea el moviment a la tresoreria. Un
ajut no s'hi registra: va per la seva sol·licitud (D-34), que porta la resolució. Per corregir-ne
un, s'anul·la el moviment amb motiu des de la tresoreria (T5). Un ingrés que arriba tard pot anar
a una activitat ja tancada, que es tria a part i es confirma: el marge congelat no canvia i
l'import és un ajust posterior (RN-M09-07). Sense MG4, «no trobat»."""

from functools import partial
from uuid import uuid4

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.charges import euros
from apps.core.models import Department
from apps.core.permissions import has_perm, request_permissions, require_perm
from apps.core.quick_add import DEPARTMENT, offer
from apps.treasury.models import CostCentre, TreasuryAccount
from apps.treasury.services import REVERSE

from . import income
from .allocation_views import CLOSED_ACTIVITIES, CONFIRM, OPEN_ACTIVITIES, _label
from .models import OtherIncome
from .views import _cents, _euros, not_future

Kind = OtherIncome.Kind


class OtherIncomeForm(forms.Form):
    key = forms.UUIDField(widget=forms.HiddenInput)  # un doble clic no fa dos ingressos
    kind = forms.ChoiceField(
        label=gettext_lazy("Tipus"), choices=[c for c in Kind.choices if c[0] != Kind.GRANT]
    )
    payer = forms.CharField(
        label=gettext_lazy("Qui el paga"),
        max_length=140,
        # S-M09-03: el nom d'un donant persona no es desa fins que la gestoria ho confirmi.
        help_text=gettext_lazy(
            "L'organisme o l'empresa. Si el donatiu és d'una persona, escriu «Anònim»."
        ),
    )
    amount = _euros(gettext_lazy("Import"))
    account = forms.ModelChoiceField(
        TreasuryAccount.objects.filter(
            active=True, kind__in=(TreasuryAccount.Kind.BANK, TreasuryAccount.Kind.CASH)
        ).order_by("name"),
        label=gettext_lazy("Compte on entra"),
        empty_label=gettext_lazy("Tria un compte"),
    )
    value_date = forms.DateField(
        label=gettext_lazy("Data de valor"),
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        validators=[not_future],
    )
    department = forms.ModelChoiceField(
        label=gettext_lazy("Departament"),
        queryset=Department.objects.filter(active=True).order_by("name"),
        empty_label=gettext_lazy("Tria un departament"),
    )
    cost_centre = forms.ModelChoiceField(
        label=gettext_lazy("Centre de cost, si en té"),
        queryset=CostCentre.selectable().order_by("department__name", "name"),
        required=False,
        empty_label=gettext_lazy("Cap"),
    )
    activity = forms.ModelChoiceField(
        label=gettext_lazy("Activitat, si és per a una"),
        queryset=OPEN_ACTIVITIES,
        required=False,
        empty_label=gettext_lazy("Cap"),
        help_text=gettext_lazy(
            "L'ingrés compta al marge de l'activitat. En blanc, compta al departament."
        ),
    )
    tancada = forms.ModelChoiceField(
        label=gettext_lazy("Activitat ja tancada"),
        queryset=CLOSED_ACTIVITIES,
        required=False,
        empty_label=gettext_lazy("Cap"),
    )
    confirmo = forms.BooleanField(
        label=gettext_lazy("Ho he comprovat: l'ingrés és d'aquesta activitat ja tancada"),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["activity"].label_from_instance = _label  # la data les distingeix
        self.fields["tancada"].label_from_instance = partial(_label, closed=True)

    def clean(self):
        """El servei rep una sola activitat: l'oberta o, amb la confirmació, la tancada."""
        data = super().clean()
        closed, confirmed = data.pop("tancada", None), data.pop("confirmo", False)
        if closed and data.get("activity"):
            self.add_error("tancada", _("Tria una sola activitat: l'oberta o la tancada."))
        elif closed and not confirmed:
            self.add_error("confirmo", CONFIRM)
        elif closed:
            data["activity"] = closed
        return data


@never_cache
@require_http_methods(["GET", "POST"])
def other_income_view(request):
    perms = request_permissions(request)
    require_perm(request, income.OTHER_INCOME)
    can_record = has_perm(request.user, income.OTHER_INCOME, write=True, permissions=perms)
    if request.method == "POST" and not can_record:
        raise Http404
    form = OtherIncomeForm(
        request.POST or None, initial={"key": uuid4(), "value_date": timezone.localdate()}
    )
    offer(request, form, department=DEPARTMENT)
    if request.method == "POST" and form.is_valid():
        data = dict(form.cleaned_data)
        data["amount_cents"] = _cents(data.pop("amount"))
        try:
            record = income.record_other_income(by=request.user, **data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(
                request,
                _("Ingrés registrat (%(amount)s). El moviment ja és a la tresoreria.")
                % {"amount": euros(record.amount_cents)},
            )
            response = redirect("administration:other_income")
            response.status_code = 303  # tornar enrere no torna a enviar el formulari
            return response
    # shortcut: sense paginació; quan n'hi hagi uns quants centenars, cal paginar-la.
    records = OtherIncome.objects.select_related(
        "department", "activity", "movement__reversal"
    ).order_by("-movement__value_date", "-pk")
    context = {
        "rows": [
            {
                "income": r,
                "amount": euros(r.amount_cents),
                "activity": _label(r.activity) if r.activity else "",
            }
            for r in records
        ],
        "form": form if can_record else None,
        "can_reverse": has_perm(request.user, REVERSE, write=True, permissions=perms),
    }
    return render(request, "expenses/other_income.html", context)
