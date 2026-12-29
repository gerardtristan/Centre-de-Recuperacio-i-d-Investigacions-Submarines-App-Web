"""Centres de busseig i tarifes de lloguer (ENC-022 a; T-M03-05 i T-M03-25; RN-M03-06 i 26; MT8).
Els veu qui té MT8, també de consulta (el responsable de cursos i sortides); els canvia qui el té
d'edició. Sense MT8, «no trobat». Els serveis de `centres` ho tornen a comprovar, deixen el
registre i avisen el tresorer i la junta de cada tarifa nova (RN-AJ-04)."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities.forms import date_field
from apps.core.money import EuroField
from apps.core.permissions import require_perm
from apps.core.quick_add import Catalogue, offer

from . import centre_prices, centres
from .models import CentreRate, DiveCentre, EquipmentType
from .views_kinds import TYPE


class CentreForm(forms.Form):
    nom = forms.CharField(label=gettext_lazy("Nom del centre"), max_length=120)
    adreca = forms.CharField(label=gettext_lazy("Adreça"), max_length=200, required=False)
    correu = forms.EmailField(label=gettext_lazy("Correu del centre"), required=False)
    telefon = forms.CharField(
        label=gettext_lazy("Telèfon del centre"), max_length=30, required=False
    )

    def fields_for_service(self) -> dict:
        data = self.cleaned_data
        return {
            "name": data["nom"],
            "address": data.get("adreca", ""),
            "contact_email": data.get("correu", ""),
            "contact_phone": data.get("telefon", ""),
        }


class NewCentreForm(CentreForm):
    """A la llista només el nom: la resta, a la fitxa."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("adreca", "correu", "telefon"):
            del self.fields[name]


CENTRE = Catalogue(  # ENC-126: un centre nou des d'un desplegable, sense tarifes
    title=gettext_lazy("Centre de busseig nou"),
    model=DiveCentre,
    permission=centres.CENTRES,
    form=NewCentreForm,
    create=lambda data, request: centres.create_centre(by=request.user, name=data["nom"]),
    add_url="administration:equipment_centre_quick_add",
    list_url="administration:equipment_centres",
)


class RateForm(forms.Form):
    tipus = forms.ModelChoiceField(
        label=gettext_lazy("Material"),
        queryset=EquipmentType.objects.filter(active=True),
        empty_label=gettext_lazy("Tria…"),
    )
    etiqueta = forms.CharField(
        label=gettext_lazy("Com en diu el centre"), max_length=80, required=False,
        help_text=gettext_lazy("Si el deixes buit, el nom del tipus."),
    )  # fmt: skip
    cost = EuroField(label=gettext_lazy("Cost per al club"))
    preu_soci = EuroField(label=gettext_lazy("Preu de soci"))
    preu_no_soci = EuroField(label=gettext_lazy("Preu de no soci"), required=False)
    des_de = date_field(gettext_lazy("Vigent des del"))
    motiu = forms.CharField(
        label=gettext_lazy("Motiu del canvi"), widget=forms.Textarea(attrs={"rows": 2})
    )


class RetireForm(forms.Form):
    linia = forms.ModelChoiceField(
        label=gettext_lazy("Línia"), queryset=CentreRate.objects.none(),
        empty_label=gettext_lazy("Tria…"),
    )  # fmt: skip
    data = date_field(
        gettext_lazy("Retirada des del"), help_text=gettext_lazy("Avui o més endavant.")
    )
    nota = forms.CharField(label=gettext_lazy("Motiu"), widget=forms.Textarea(attrs={"rows": 2}))


def _see(request) -> bool:
    """MT8 per veure; torna si també el pot editar."""
    require_perm(request, centres.CENTRES)
    return centres.allowed(request.user)


def _done(name, *args):
    response = redirect(name, *args)
    response.status_code = 303  # tornar enrere no torna a enviar el formulari
    return response


def _current(centre):
    """Les versions vigents (ni substituïdes ni retirades) de cada línia del centre."""
    return centre.rates.filter(superseded_by__isnull=True, retired_on__isnull=True).select_related(
        "equipment_type"
    )


@never_cache
@require_http_methods(["GET", "POST"])
def centres_view(request):
    can_edit = _see(request)
    form = NewCentreForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if not can_edit:
            raise Http404
        if form.is_valid():
            try:
                centre = centres.create_centre(by=request.user, name=form.cleaned_data["nom"])
            except ValidationError as error:
                form.add_error(None, error.messages)  # el servei en diu `name`; aquí és `nom`
            else:
                messages.success(request, _("Centre afegit. Ara pots entrar-ne les tarifes."))
                return _done("administration:equipment_centre", centre.pk)
    rows = [{"centre": c, "rates": _current(c).count()} for c in DiveCentre.objects.all()]
    return render(
        request, "equipment/centres.html", {"rows": rows, "form": form, "can_edit": can_edit}
    )


def _post_centre(request, centre, forms_) -> bool:
    """Desa les dades, (des)activa, afegeix una tarifa o en retira una. Torna si s'ha fet."""
    post, by = request.POST, request.user
    try:
        if "desa" in post:
            if not forms_["centre"].is_valid():
                return False
            centres.update_centre(centre, by=by, **forms_["centre"].fields_for_service())
            messages.success(request, _("Dades desades."))
        elif "actiu" in post:
            centres.update_centre(centre, by=by, active=post["actiu"] == "1")
            messages.success(request, _("Estat del centre canviat."))
        elif "tarifa" in post:
            form = forms_["rate"]
            if not form.is_valid():
                return False
            data = form.cleaned_data
            kind = data["tipus"]
            previous = _current(centre).filter(equipment_type=kind)
            centres.add_rate(
                centre, label=data["etiqueta"] or kind.name, equipment_type=kind,
                cost_cents=data["cost"], member_price_cents=data["preu_soci"],
                non_member_price_cents=data["preu_no_soci"], valid_from=data["des_de"],
                note=data["motiu"], by=by,
                replaces=previous.order_by("-valid_from", "-pk").first(),
            )  # fmt: skip
            messages.success(request, _("Tarifa desada. S'ha avisat el tresorer i la junta."))
        elif "retira" in post:
            form = forms_["retire"]
            if not form.is_valid():
                return False
            data = form.cleaned_data
            centres.retire_rate(data["linia"], retired_on=data["data"], note=data["nota"], by=by)
            messages.success(request, _("Línia retirada."))
        else:
            return False
    except ValidationError as error:
        key = "retire" if "retira" in post else "rate" if "tarifa" in post else "centre"
        forms_[key].add_error(None, error.messages)
        return False
    return True


@never_cache
@require_http_methods(["GET", "POST"])
def centre_view(request, centre_id):
    can_edit = _see(request)
    centre = get_object_or_404(DiveCentre, pk=centre_id)
    post = request.POST if request.method == "POST" else None
    if post is not None and not can_edit:
        raise Http404
    current = _current(centre).order_by("equipment_type__name", "label")
    initial = {"nom": centre.name, "adreca": centre.address, "correu": centre.contact_email,
               "telefon": centre.contact_phone}  # fmt: skip
    forms_ = {
        "centre": CentreForm(post if post and "desa" in post else None, initial=initial),
        "rate": RateForm(
            post if post and "tarifa" in post else None, initial={"des_de": timezone.localdate()}
        ),
        "retire": RetireForm(
            post if post and "retira" in post else None, initial={"data": timezone.localdate()}
        ),
    }
    offer(request, forms_["rate"], tipus=TYPE)
    choice = forms_["retire"].fields["linia"]
    choice.queryset = current
    choice.label_from_instance = lambda r: f"{r.label} ({r.valid_from:%d/%m/%Y})"
    if post is not None and _post_centre(request, centre, forms_):
        return _done("administration:equipment_centre", centre.pk)
    centre.refresh_from_db()
    history = centre.rates.select_related("equipment_type", "created_by").order_by(
        "-valid_from", "-pk"
    )
    context = {
        "centre": centre,
        "can_edit": can_edit,
        "current": current,
        "history": history,
        "form": forms_["centre"],
        "rate_form": forms_["rate"],
        "retire_form": forms_["retire"],
        "sees_base": centre_prices.can_view(request.user),  # AC21, com la pantalla del preu base
    }
    if context["sees_base"]:
        context["base"] = centre_prices.price_on(centre, timezone.localdate())
        context["sets_base"] = centre_prices.can_edit(request.user)
    return render(request, "equipment/centre.html", context)
