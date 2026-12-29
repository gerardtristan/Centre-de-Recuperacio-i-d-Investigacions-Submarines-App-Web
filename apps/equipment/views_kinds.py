"""El catàleg de material (ENC-039 i ENC-152; VC-27 i VC-28): tipus, cost i preu d'ús.
El veu qui té MT8 o veu l'apartat «Material» dels ajustos; el cost i el preu, només amb l'apartat.
Cada tipus el canvia qui té MT8 d'edició; els imports, qui té `settings.edit.equipment.usage_rates`.
Sense cap dels dos, «no trobat». Els serveis (`kinds` i `usage_rates`) ho tornen a comprovar."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core import business_settings
from apps.core.money import EuroField
from apps.core.permissions import has_perm, permission_required, require_perm
from apps.core.quick_add import Catalogue, offer

from . import kinds, rental_charges, usage_rates
from .access import TYPES, allowed
from .models import EquipmentType


class TypeForm(forms.Form):
    nom = forms.CharField(label=gettext_lazy("Nom del tipus"), max_length=60)
    mida = forms.ChoiceField(
        label=gettext_lazy("Mida"), choices=EquipmentType.Sizing.choices,
        help_text=gettext_lazy("Què s'apunta de cada peça: la talla, els litres o res."),
    )  # fmt: skip
    revisio = forms.BooleanField(
        label=gettext_lazy("Cal revisió periòdica"), required=False,
        help_text=gettext_lazy("Cada peça portarà la data de la propera revisió."),
    )  # fmt: skip

    def fields_for_service(self) -> dict:
        data = self.cleaned_data
        return {"name": data["nom"], "sizing": data["mida"], "requires_review": data["revisio"]}


TYPE = Catalogue(  # ENC-126: un tipus nou des d'un desplegable
    title=gettext_lazy("Tipus de material nou"),
    model=EquipmentType,
    permission=TYPES,
    form=TypeForm,
    create=lambda data, request: kinds.create_type(
        by=request.user, name=data["nom"], sizing=data["mida"], requires_review=data["revisio"]
    ),
    add_url="administration:equipment_type_quick_add",
    list_url="administration:equipment_types",
)


class EditTypeForm(TypeForm):
    actiu = forms.BooleanField(
        label=gettext_lazy("Actiu"), required=False,
        help_text=gettext_lazy(
            "Un tipus desactivat no surt a les peces noves ni al material per assignar, i no es "
            "demana a les inscripcions noves. Les peces que ja hi ha el conserven."
        ),
    )  # fmt: skip

    def __init__(self, *args, fixed_size, **kwargs):
        super().__init__(*args, **kwargs)
        if fixed_size:
            self.fields["mida"].disabled = True
            self.fields["mida"].help_text = _("No es pot canviar: aquest tipus ja es fa servir.")

    def fields_for_service(self) -> dict:
        return {**super().fields_for_service(), "active": self.cleaned_data["actiu"]}


class UsageRateForm(forms.Form):
    tipus = forms.ModelChoiceField(
        label=gettext_lazy("Tipus de material"),
        queryset=EquipmentType.objects.filter(active=True).order_by("name"),
        empty_label=gettext_lazy("Tria…"),
    )
    cost = EuroField(
        label=gettext_lazy("Cost per dia"), required=False, min_cents=0, max_cents=9_999_999,
        help_text=gettext_lazy("El que costa al club. En blanc, no canvia."),
    )  # fmt: skip
    preu_soci = EuroField(
        label=gettext_lazy("Preu per dia per a un soci"), required=False, min_cents=0,
        max_cents=9_999_999, help_text=gettext_lazy("En blanc, no canvia. 0,00 € vol dir gratuït."),
    )  # fmt: skip
    preu_general = EuroField(
        label=gettext_lazy("Preu per dia per a un no soci"), required=False, min_cents=0,
        max_cents=9_999_999, help_text=gettext_lazy("El de qui s\'inscriu amb el preu de no soci."),
    )  # fmt: skip
    sense_preu = forms.BooleanField(
        label=gettext_lazy("Treu-li el preu"), required=False,
        help_text=gettext_lazy("Sense preu, no es cobra."),
    )  # fmt: skip
    des_de = forms.DateField(
        label=gettext_lazy("Vigent des del"),
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    nota = forms.CharField(
        label=gettext_lazy("Motiu del canvi"), widget=forms.Textarea(attrs={"rows": 2})
    )

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        prices = [data["preu_soci"], data["preu_general"]]
        written = [price is not None for price in prices]
        if data["sense_preu"] and any(written):
            self.add_error("sense_preu", _("O li treus el preu, o n'hi poses un."))
        elif any(written) and not all(written):
            name = "preu_general" if written[0] else "preu_soci"
            self.add_error(name, _("Calen els dos preus: el de soci i el de no soci."))
        elif data["cost"] is None and not any(written) and not data["sense_preu"]:
            self.add_error(None, _("Escriu el cost, els preus o tot alhora."))
        return data

    @transaction.atomic
    def save(self, by):
        data = self.cleaned_data
        version = {"valid_from": data["des_de"], "note": data["nota"], "by": by}
        if data["cost"] is not None:
            usage_rates.set_rate(data["tipus"], cost_per_day_cents=data["cost"], **version)
        if data["sense_preu"] or data["preu_soci"] is not None:
            usage_rates.set_price(
                data["tipus"], member_price_cents=data["preu_soci"],
                non_member_price_cents=data["preu_general"], **version,
            )  # fmt: skip


def _saved(form, save) -> bool:
    if not form.is_valid():
        return False
    try:
        save(**form.fields_for_service())
    except ValidationError as error:
        form.add_error(None, error)
        return False
    return True


def _done():
    response = redirect("administration:equipment_types")
    response.status_code = 303  # tornar enrere no torna a enviar el formulari
    return response


@never_cache
@require_http_methods(["GET", "POST"])
def types_view(request):
    sees_prices = business_settings.can_view(request.user, usage_rates.SECTION)
    if not sees_prices:
        require_perm(request, TYPES)
    can_edit = allowed(request.user, TYPES)
    sets_prices = has_perm(request.user, usage_rates.EDIT, write=True)
    post = request.POST if request.method == "POST" else None
    costing = post is not None and "tipus" in post  # quin dels dos formularis s'envia
    form = TypeForm(None if costing else post)
    price_form = None
    if sets_prices:
        price_form = UsageRateForm(
            post if costing else None, initial={"des_de": timezone.localdate()}
        )
        offer(request, price_form, tipus=TYPE)
    if post is not None:
        if not (sets_prices if costing else can_edit):
            raise Http404
        if costing and price_form.is_valid():
            try:
                price_form.save(request.user)
            except ValidationError as error:
                price_form.add_error(None, error.messages)
            else:
                messages.success(request, _("Canvi desat. S'ha avisat el tresorer i la junta."))
                return _done()
        elif not costing and _saved(
            form, lambda **fields: kinds.create_type(by=request.user, **fields)
        ):
            messages.success(request, _("Tipus de material afegit."))
            return _done()
    usage = {}
    if sees_prices:
        usage = {row["type"].pk: row for row in usage_rates.rates(viewer=request.user)}
    context = {
        "rows": [{"type": t, "usage": usage.get(t.pk)} for t in EquipmentType.objects.all()],
        "form": form,
        "price_form": price_form,
        "can_edit": can_edit,
        "sees_prices": sees_prices,
        "charged": rental_charges.enabled(),
    }
    return render(request, "equipment/types.html", context)


@never_cache
@permission_required(TYPES, write=True)
@require_http_methods(["GET", "POST"])
def type_view(request, type_id):
    kind = get_object_or_404(EquipmentType, pk=type_id)
    initial = {"nom": kind.name, "mida": kind.sizing, "revisio": kind.requires_review,
               "actiu": kind.active}  # fmt: skip
    post = request.POST if request.method == "POST" else None
    form = EditTypeForm(post, initial=initial, fixed_size=kinds.in_use(kind))
    if post is not None and _saved(
        form, lambda **fields: kinds.update_type(kind, by=request.user, **fields)
    ):
        messages.success(request, _("Tipus de material desat."))
        return _done()
    context = {"type": kind, "form": form, "usage": kinds.usage(kind)}
    return render(request, "equipment/type.html", context)
