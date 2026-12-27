"""Pàgina dels tipus de material (ENC-039; VC-27; MT8). Els veu qui té MT8, també de consulta;
els canvia qui el té d'edició. Sense MT8, «no trobat». El servei (`kinds`) ho torna a comprovar."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.permissions import permission_required
from apps.core.quick_add import Catalogue

from . import kinds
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
@permission_required(TYPES)
@require_http_methods(["GET", "POST"])
def types_view(request):
    can_edit = allowed(request.user, TYPES)
    form = TypeForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if not can_edit:
            raise Http404
        if _saved(form, lambda **fields: kinds.create_type(by=request.user, **fields)):
            messages.success(request, _("Tipus de material afegit."))
            return _done()
    context = {"types": EquipmentType.objects.all(), "form": form, "can_edit": can_edit}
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
