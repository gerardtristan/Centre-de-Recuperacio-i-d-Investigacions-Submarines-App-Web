"""Administració del 06: llistat de llicències, tramitació i exportació (T-M06-09 i T-M06-10,
vistes v1; LC4, LC5 i C6). Sense permís, «no trobat»: ho comproven els serveis i, abans, el
decorador. Sense wireframe propi: segueix les pantalles de la tresoreria."""

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.core import business_settings
from apps.core.charges import MANUAL_PAYMENT, euros
from apps.core.listing import Listing, ListingForm
from apps.core.money import EuroField
from apps.core.permissions import has_perm, request_permissions, require_perm
from apps.core.quick_add import Catalogue
from apps.members.services import membership_fees

from . import documents, filing, imports, listing, prices, reminders, services, types
from .document_views import row_or_404
from .models import Licence, LicenceDocumentType, LicencePrice, LicenceType, ValidityRule
from .services import NON_MEMBERS_ENABLED, LicenceRequestError

LIST_URL = "administration:licences"


class ListFilterForm(ListingForm):
    tipus = forms.ModelChoiceField(
        label=gettext_lazy("Tipus"), required=False, queryset=LicenceType.objects.order_by("name"),
        empty_label=gettext_lazy("Tots"),
    )  # fmt: skip
    estat = forms.ChoiceField(
        label=gettext_lazy("Estat"), required=False,
        choices=[("", gettext_lazy("Tots")), *Licence.Display.choices],
    )  # fmt: skip
    categoria = forms.ChoiceField(
        label=gettext_lazy("Categoria"), required=False,
        choices=[("", gettext_lazy("Totes")), *LicenceType.Category.choices],
    )  # fmt: skip
    venciment = forms.TypedChoiceField(
        label=gettext_lazy("Caduca d'aquí a"), required=False, coerce=int, empty_value=None,
    )  # fmt: skip

    def __init__(self, request, *, details: bool):
        super().__init__(
            request,
            search_label=_("Titular o número federatiu") if details else _("Titular"),
            date_label=_("Caducitat") if details else None,
        )
        if not details:  # sense C6 no es filtra per categoria ni per venciment (CA-M06-33)
            del self.fields["categoria"], self.fields["venciment"]
            return
        # Els trams dels avisos (`licences.reminder_days`, CA-M06-26), no una llista al codi.
        days = sorted(set(business_settings.get(reminders.REMINDER_DAYS)), reverse=True)
        self.fields["venciment"].choices = [("", _("Qualsevol data"))] + [
            (str(n), ngettext("%(n)s dia o menys", "%(n)s dies o menys", n) % {"n": n})
            for n in days
        ]


class ActivateForm(forms.Form):
    numero = forms.CharField(label=gettext_lazy("Número federatiu"), max_length=30)


@never_cache
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-120)
def list_view(request):
    perms = request_permissions(request)
    require_perm(request, listing.LIST_PERMISSION)
    details = has_perm(request.user, listing.DETAILS_FIELD, permissions=perms)
    form = ListFilterForm(request, details=details)
    data = form.filters
    licences = listing.found(
        request.user,
        licence_type=data.get("tipus"),
        status=data.get("estat") or None,
        category=data.get("categoria") or None,
        expiring_within=data.get("venciment"),
        text=data.get("q", ""),
        dates={name: data[name] for name in ("des_de", "fins_a") if data.get(name)},
    )
    found = Listing(
        request,
        form,
        licences,
        orders=listing.orders(details, timezone.localdate()),
        default="caduca" if details else "titular",
    )
    context = {
        "rows": listing.rows(request.user, found.page),
        "details": details,
        "can_file": has_perm(request.user, filing.FILE_PERMISSION, write=True, permissions=perms),
        "can_import": has_perm(request.user, imports.PERMISSION, write=True, permissions=perms),
        "can_declare": has_perm(
            request.user, services.DECLARE_PERMISSION, write=True, permissions=perms
        ),
        "can_cancel": has_perm(
            request.user, services.CANCEL_PERMISSION, write=True, permissions=perms
        ),
        "can_pay": has_perm(request.user, MANUAL_PAYMENT, write=True, permissions=perms),
        "can_documents": has_perm(request.user, documents.PERMISSION, permissions=perms),
        "paid_count": Licence.objects.filter(status=Licence.Status.PAID).count(),
        "unconfirmed_count": imports.to_confirm_count(request.user),
    }
    return found.render("licences/list.html", context)


@never_cache
@require_POST
def file_view(request, licence_id):
    require_perm(request, filing.FILE_PERMISSION, write=True)
    licence = get_object_or_404(Licence, pk=licence_id)
    try:
        filing.mark_filed(licence, actor=request.user)
    except LicenceRequestError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, _("Llicència marcada com a tramitada."))
    return redirect(LIST_URL)


@never_cache
@require_http_methods(["GET", "POST"])
def activate_view(request, licence_id):
    require_perm(request, filing.FILE_PERMISSION, write=True)
    licence = get_object_or_404(
        Licence.objects.select_related("person", "licence_type"), pk=licence_id
    )
    form = ActivateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            filing.mark_active(licence, form.cleaned_data["numero"], actor=request.user)
        except LicenceRequestError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, _("Llicència vigent."))
            return redirect(LIST_URL)
    return render(request, "licences/activate.html", {"licence": licence, "form": form})


class CancelForm(forms.Form):
    motiu = forms.CharField(
        label=gettext_lazy("Motiu"), widget=forms.Textarea(attrs={"rows": 3}), max_length=500
    )


@never_cache
@require_http_methods(["GET", "POST"])
def cancel_view(request, licence_id):
    """ENC-007 (T-M06-12; RN-M06-09; LC6): cancel·lar amb motiu una de sol·licitada, pagada o
    tramitada. El servei torna a comprovar el permís i l'estat, anul·la el càrrec pendent o deixa
    la proposta de devolució si ja s'havia pagat."""
    require_perm(request, services.CANCEL_PERMISSION, write=True)
    licence = get_object_or_404(
        Licence.objects.select_related("person", "licence_type", "charge"), pk=licence_id
    )
    form = CancelForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.cancel(licence, form.cleaned_data["motiu"], actor=request.user)
        except LicenceRequestError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, _("Llicència cancel·lada."))
            return redirect(LIST_URL)
    charge = licence.charge
    context = {
        "licence": licence,
        "form": form,
        "cancellable": licence.status in services.CANCELLABLE,
        "charge_status": charge.status if charge else None,
        "amount": euros(charge.amount_cents) if charge else None,
    }
    return render(request, "licences/cancel.html", context)


@never_cache
@require_POST
def export_view(request):
    require_perm(request, filing.FILE_PERMISSION, write=True)
    name, content = filing.export(request.user)
    response = HttpResponse(content, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    return response


# --- Tipus i preus (vistes v2; LC8) -----------------------------------------------------------

PRICES_URL = "administration:licences_prices"


class TypeForm(forms.Form):
    nom = forms.CharField(label=gettext_lazy("Nom"), max_length=80)
    categoria = forms.ChoiceField(
        label=gettext_lazy("Categoria"), choices=LicenceType.Category.choices
    )
    durada = forms.ChoiceField(label=gettext_lazy("Durada"), choices=ValidityRule.choices)


TYPE = Catalogue(  # ENC-126: un tipus nou des d'un desplegable, sense preu
    title=gettext_lazy("Tipus de llicència nou"),
    model=LicenceType,
    permission=types.PERMISSION,
    form=TypeForm,
    create=lambda data, request: types.create_type(
        name=data["nom"], category=data["categoria"], validity_rule=data["durada"],
        actor=request.user,
    ),
    add_url="administration:licence_type_quick_add",
    list_url=PRICES_URL,
)  # fmt: skip


class DocumentTypeForm(forms.Form):
    nom = forms.CharField(label=gettext_lazy("Nom del document nou"), max_length=80)


class PriceForm(forms.Form):
    tipus = forms.ModelChoiceField(
        label=gettext_lazy("Tipus"),
        queryset=LicenceType.objects.order_by("name"),
        empty_label=gettext_lazy("Tria un tipus"),
    )
    federacio = EuroField(label=gettext_lazy("Preu de la federació (preu de soci)"), min_cents=1)
    recarrec = EuroField(label=gettext_lazy("Recàrrec de no soci"), min_cents=0)
    des_de = forms.DateField(
        label=gettext_lazy("Per a llicències que comencin des del"),
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    fins_a = forms.DateField(
        label=gettext_lazy("Fins al (opcional, per als trams)"), required=False,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )  # fmt: skip
    nota = forms.CharField(label=gettext_lazy("Nota"), widget=forms.Textarea(attrs={"rows": 2}))


def _type_rows(today):
    rows = []
    for licence_type in LicenceType.objects.order_by("name"):
        price = prices.applicable(licence_type, today)
        rows.append({
            "type": licence_type,
            "member": price and euros(price.amount_cents(LicencePrice.Kind.MEMBER)),
            "non_member": price and euros(price.amount_cents(LicencePrice.Kind.NON_MEMBER)),
        })  # fmt: skip
    return rows


def _change_documents(request) -> str:
    """ENC-134 (RN-M06-29): la casella «Demana còpia del DNI» d'un tipus de llicència, o el nom o
    l'estat d'un tipus de document. Torna el missatge."""
    data, actor = request.POST, request.user
    if "copia_dni" in data:
        licence_type = row_or_404(LicenceType, data.get("tipus"))
        required = data["copia_dni"] == "1"
        types.set_requires_identity_copy(licence_type, required, actor=actor)
        if required:
            return _("Desat: aquest tipus demana la còpia del DNI.")
        return _("Desat: ja no la demana. Les còpies que hi havia s'esborraran soles.")
    document_type = row_or_404(LicenceDocumentType, data.get("document"))
    if "document_nom" in data:
        types.rename_document_type(document_type, data["document_nom"], actor=actor)
    else:
        types.set_document_type_active(document_type, data["document_actiu"] == "1", actor=actor)
    return _("Tipus de document actualitzat.")


@never_cache
@require_http_methods(["GET", "POST"])
def prices_view(request):
    """GET: tipus, preu vigent avui i historial de versions. POST (només «Sí»): un tipus nou,
    activar-lo o desactivar-lo, una versió de preu nova (nota obligatòria, avís) o els documents
    que es demanen (`_change_documents`)."""
    scope = require_perm(request, types.PERMISSION)
    can_edit = scope == "all"
    type_form = TypeForm(request.POST if "nou_tipus" in request.POST else None, prefix="t")
    price_form = PriceForm(request.POST if "nou_preu" in request.POST else None, prefix="p")
    document_form = DocumentTypeForm(
        request.POST if "nou_document" in request.POST else None, prefix="d"
    )
    if request.method == "POST":
        if not can_edit:
            raise Http404
        if {"copia_dni", "document_nom", "document_actiu"} & request.POST.keys():
            try:
                messages.success(request, _change_documents(request))
            except ValidationError as error:
                messages.error(request, " ".join(error.messages))
            return redirect(PRICES_URL)
        try:
            if "nou_document" in request.POST and document_form.is_valid():
                types.create_document_type(
                    name=document_form.cleaned_data["nom"], actor=request.user
                )
                messages.success(request, _("Tipus de document creat."))
                return redirect(PRICES_URL)
            if "nou_tipus" in request.POST and type_form.is_valid():
                data = type_form.cleaned_data
                types.create_type(name=data["nom"], category=data["categoria"],
                                  validity_rule=data["durada"], actor=request.user)  # fmt: skip
                messages.success(request, _("Tipus de llicència creat."))
                return redirect(PRICES_URL)
            if "actiu" in request.POST:
                licence_type = row_or_404(LicenceType, request.POST.get("tipus"))
                types.set_active(licence_type, request.POST["actiu"] == "1", actor=request.user)
                messages.success(request, _("Tipus de llicència actualitzat."))
                return redirect(PRICES_URL)
            if "nou_preu" in request.POST and price_form.is_valid():
                data = price_form.cleaned_data
                prices.add_price(
                    data["tipus"], federation_cost_cents=data["federacio"],
                    non_member_surcharge_cents=data["recarrec"],
                    valid_from=data["des_de"], valid_to=data["fins_a"], note=data["nota"],
                    actor=request.user,
                )  # fmt: skip
                messages.success(
                    request, _("Preu desat. S'ha avisat el tresorer, la junta i la secretaria.")
                )
                return redirect(PRICES_URL)
        except ValidationError as error:
            if "nou_document" in request.POST:
                form = document_form
            else:
                form = type_form if "nou_tipus" in request.POST else price_form
            form.add_error(None, error.messages)
    context = {
        "rows": _type_rows(timezone.localdate()),
        # shortcut: les 50 versions més recents; si en calen més, paginar-les
        "history": [
            {
                "price": p,
                "cost": euros(p.federation_cost_cents),
                "surcharge": euros(p.non_member_surcharge_cents),
            }
            for p in LicencePrice.objects.select_related("licence_type").order_by("-pk")[:50]
        ],  # fmt: skip
        "can_edit": can_edit,
        "type_form": type_form,
        "price_form": price_form,
        "document_types": LicenceDocumentType.objects.order_by("-is_identity", "name"),
        "document_form": document_form,
    }
    return render(request, "licences/prices.html", context)


# --- Pàgina pública per a no socis (T-M06-07) ----------------------------------------------------


@login_not_required  # ruta pública declarada (RN-40): cap dada personal, només tipus i preus
@never_cache
@require_http_methods(["GET"])
def public_view(request):
    """CA-M06-06 (RN-M06-03 i 07): «no trobat» si la junta no ha activat l'opció de no socis;
    si l'ha activada, la comparació de preus de cada tipus i la quota anual de soci."""
    if not business_settings.get(NON_MEMBERS_ENABLED):
        raise Http404
    today = timezone.localdate()
    rows = [
        {"name": row.name, "description": row.description, "validity": row.validity,
         "member": euros(row.member_cents), "non_member": euros(row.non_member_cents),
         "saving": euros(row.saving_cents)}
        for row in prices.comparison(today)
    ]  # fmt: skip
    fees = [{"name": name, "amount": euros(cents)} for name, cents in membership_fees(today)]
    return render(request, "licences/public.html", {"rows": rows, "fees": fees})
