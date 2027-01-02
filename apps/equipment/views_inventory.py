"""Inventari de peces (ENC-006 a; T-M03-03; RN-M03-04 i 05; MT3). La llista amb l'alta d'una peça
i la fitxa amb l'edició, el canvi d'estat, la baixa amb motiu i l'historial. Tot amb MT3: sense,
«no trobat». Els serveis d'`inventory` ho tornen a comprovar i deixen el registre. La llista es
busca, es filtra i s'ordena amb el servei comú (ENC-121)."""

from decimal import Decimal

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Case, CharField, Value, When
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core import dates
from apps.core.charges import euros
from apps.core.listing import Listing, ListingForm, between, by_label
from apps.core.money import EuroDecimalField
from apps.core.permissions import has_perm, require_perm
from apps.core.quick_add import offer

from . import inventory
from .access import INVENTORY, LOAD, TYPES, allowed
from .models import EquipmentItem, EquipmentType
from .views_kinds import TYPE

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
S = EquipmentItem.Status
ACTIONS = {
    inventory.ITEM_CREATED: gettext_lazy("Alta"),
    inventory.ITEM_CHANGED: gettext_lazy("Dades"),
    inventory.ITEM_STATUS: gettext_lazy("Estat"),
}
FIELDS = {
    "size": gettext_lazy("Talla"),
    "litres": gettext_lazy("Litres"),
    "purchased_on": gettext_lazy("Data de compra"),
    "purchase_cost_cents": gettext_lazy("Cost de compra"),
    "next_review_on": gettext_lazy("Propera revisió"),
    "notes": gettext_lazy("Notes"),
}


ORDERS = {
    "codi": ["code"],
    "tipus": ["type__name", "code"],
    "revisio": ["next_review_on"],
    "estat": [  # com es llegeix a la taula: una peça lliurada és «En ús»
        Case(
            When(status=S.AVAILABLE, in_use=True, then=Value(gettext_lazy("En ús"), CharField())),
            default=by_label("status", S.choices),
        ),
        "code",
    ],
    "alta": ["created_at"],
}


class ItemForm(forms.Form):
    """Les dades d'una peça. La talla o els litres, segons el tipus (el servei ho comprova)."""

    talla = forms.CharField(
        label=gettext_lazy("Talla"), required=False, max_length=10,
        help_text=gettext_lazy("Només per als tipus amb talla."),
    )  # fmt: skip
    litres = forms.DecimalField(
        label=gettext_lazy("Litres"), required=False, max_digits=4, decimal_places=1,
        localize=True, help_text=gettext_lazy("Només per a les ampolles."),
    )  # fmt: skip
    data_compra = forms.DateField(label=gettext_lazy("Data de compra"), required=False, widget=DATE)
    cost = EuroDecimalField(
        label=gettext_lazy("Cost de compra"), required=False, min_cents=0, max_cents=999_999_999
    )
    propera_revisio = forms.DateField(
        label=gettext_lazy("Propera revisió"), required=False,
        widget=dates.DateInput(gettext_lazy("Propera revisió"), format="%Y-%m-%d"),
        help_text=gettext_lazy("Obligatòria per als tipus que porten revisió."),
    )  # fmt: skip
    notes = forms.CharField(
        label=gettext_lazy("Notes"), required=False, widget=forms.Textarea(attrs={"rows": 2})
    )

    def fields_for_service(self) -> dict:
        data = self.cleaned_data
        cost = data["cost"]
        return {
            "size": data.get("talla", ""),
            "litres": data.get("litres"),
            "purchased_on": data["data_compra"],
            "purchase_cost_cents": None if cost is None else int(cost * 100),
            "next_review_on": data["propera_revisio"],
            "notes": data["notes"],
        }

    @classmethod
    def initial_for(cls, item) -> dict:
        cents = item.purchase_cost_cents
        return {
            "talla": item.size,
            "litres": item.litres,
            "data_compra": item.purchased_on,
            "cost": None if cents is None else Decimal(cents).scaleb(-2),
            "propera_revisio": item.next_review_on,
            "notes": item.notes,
        }


class NewItemForm(ItemForm):
    tipus = forms.ModelChoiceField(
        label=gettext_lazy("Tipus de material"),
        queryset=EquipmentType.objects.filter(active=True),
        empty_label=gettext_lazy("Tria…"),
    )
    codi = forms.CharField(
        label=gettext_lazy("Codi"), required=False, max_length=20,
        help_text=gettext_lazy("Si el deixes buit, el següent número de l'inventari."),
    )  # fmt: skip
    field_order = ["tipus", "codi"]


class RetireForm(forms.Form):
    motiu = forms.CharField(
        label=gettext_lazy("Motiu de la baixa"), widget=forms.Textarea(attrs={"rows": 2})
    )


def _see(request) -> bool:
    """MT3 per veure; torna si també el pot editar."""
    require_perm(request, INVENTORY)
    return allowed(request.user, INVENTORY)


def _done(name, *args):
    response = redirect(name, *args)
    response.status_code = 303  # tornar enrere no torna a enviar el formulari
    return response


class InventoryFilterForm(ListingForm):
    estat = forms.ChoiceField(  # MAN-91: on porta «Per fer ara»
        label=gettext_lazy("Estat"), required=False,
        choices=[("", gettext_lazy("Tots")), *S.choices],
    )  # fmt: skip


@never_cache
@require_http_methods(["GET", "POST"])
def inventory_view(request):
    can_edit = _see(request)
    # Aquí hi arriben dos formularis: la barra del llistat, que sempre envia l'ordre, i l'alta.
    adding = request.method == "POST" and "ordre" not in request.POST
    form = NewItemForm(request.POST if adding else None)
    offer(request, form, tipus=TYPE)
    if adding:
        if not can_edit:
            raise Http404
        if form.is_valid():
            try:
                item = inventory.create_item(
                    equipment_type=form.cleaned_data["tipus"], code=form.cleaned_data["codi"],
                    by=request.user, **form.fields_for_service(),
                )  # fmt: skip
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, _("Peça %(code)s afegida.") % {"code": item.code})
                return _done("administration:equipment_item", item.pk)
    bar = InventoryFilterForm(
        request, search_label=gettext_lazy("Codi o tipus"), date_label=gettext_lazy("Alta")
    )
    items = inventory.listed(bar.filters.get("q"))
    items = items.filter(between(bar.filters, "created_at__date"))
    if status := bar.filters.get("estat"):
        items = items.filter(status=status)
    listing = Listing(request, bar, items, orders=ORDERS, default="-alta")
    context = {
        "listing": listing,
        "form": form,
        "can_edit": can_edit,
        "can_load": allowed(request.user, LOAD),
        "can_types": has_perm(request.user, TYPES),
    }
    if adding:  # l'alta, amb els errors
        return render(request, "equipment/inventory.html", context)
    return listing.render("equipment/inventory.html", context)


def _history(item) -> list[dict]:
    statuses = dict(S.choices)
    rows = []
    for entry in inventory.history(item).select_related("actor_account"):
        old, new = entry.old_value, entry.new_value
        if entry.field == "status":
            old, new = statuses.get(old, old), statuses.get(new, new)
        elif entry.field == "purchase_cost_cents":  # al registre, en cèntims; a la vista, no
            old, new = (None if cents is None else euros(cents) for cents in (old, new))
        rows.append({
            "entry": entry,
            "action": ACTIONS.get(entry.action, entry.action),
            # L'estat ja és l'acció: no cal repetir-lo.
            "field": "" if entry.field == "status" else FIELDS.get(entry.field, entry.field),
            "old": old,
            "new": new,
        })  # fmt: skip
    return rows


def _post_item(request, item, form, retire_form):
    """Desa, canvia l'estat o dona de baixa. Torna si s'ha fet."""
    post = request.POST
    try:
        if "desa" in post:
            if not form.is_valid():
                return False
            fields = form.fields_for_service()
            inventory.update_item(item, by=request.user, **fields)
            messages.success(request, _("Dades desades."))
        elif "baixa" in post:
            if not retire_form.is_valid():
                return False
            inventory.change_status(
                item, S.RETIRED, by=request.user, reason=retire_form.cleaned_data["motiu"]
            )
            messages.success(request, _("Peça donada de baixa."))
        elif post.get("estat") in (S.AVAILABLE, S.IN_REVIEW):
            inventory.change_status(item, post["estat"], by=request.user)
            messages.success(request, _("Estat canviat."))
        else:
            messages.error(request, _("Aquest canvi d'estat no és permès."))
            return False
    except ValidationError as error:
        target = retire_form if "baixa" in post else form
        target.add_error(None, error)
        if "desa" not in post and "baixa" not in post:
            messages.error(request, " ".join(error.messages))
        return False
    return True


@never_cache
@require_http_methods(["GET", "POST"])
def item_view(request, item_id):
    can_edit = _see(request)
    items = inventory.with_use(EquipmentItem.objects.select_related("type"))
    item = get_object_or_404(items, pk=item_id)
    post = request.POST if request.method == "POST" else None
    if post is not None and not can_edit:
        raise Http404
    form = ItemForm(post if post and "desa" in post else None, initial=ItemForm.initial_for(item))
    # El tipus ja és conegut: només la mida que porta (RN-M03-05).
    sizing = item.type.sizing
    if sizing != EquipmentType.Sizing.SIZE:
        del form.fields["talla"]
    if sizing != EquipmentType.Sizing.LITRES:
        del form.fields["litres"]
    retire_form = RetireForm(post if post and "baixa" in post else None)
    if post is not None and _post_item(request, item, form, retire_form):
        return _done("administration:equipment_item", item.pk)
    item.refresh_from_db()
    context = {
        "item": item,
        "cost": None if item.purchase_cost_cents is None else euros(item.purchase_cost_cents),
        "can_edit": can_edit and item.status != S.RETIRED,
        "form": form,
        "retire_form": retire_form,
        "to_status": [s for s in inventory.TRANSITIONS.get(item.status, ()) if s != S.RETIRED],
        "statuses": S,
        "history": _history(item),
    }
    return render(request, "equipment/item.html", context)
