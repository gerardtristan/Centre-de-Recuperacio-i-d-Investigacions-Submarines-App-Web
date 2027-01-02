"""Revisions del material (ENC-006 c; T-M03-14; RN-M03-15; CA-M03-12; MT11): les peces que vencen
o han vençut, les revisions obertes, programar-ne una, marcar-la enviada i tancar-la. Tot amb MT11:
sense, «no trobat». Els serveis de `reviews` ho tornen a comprovar i deixen el registre. Els dies
d'avís són l'ajust `equipment.review_notice_days` (VC-29). Les dues taules responen a la mateixa
barra (ENC-121); l'ordre i les pàgines són de les revisions obertes. Amb el filtre «Peces que
vencen» només surten les peces (MAN-91)."""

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

from apps.core import dates
from apps.core.charges import euros
from apps.core.listing import Listing, ListingForm, between, by_label, matches
from apps.core.money import EuroDecimalField
from apps.core.permissions import require_perm

from . import inventory, reviews
from .access import REVIEWS, allowed
from .models import EquipmentItem, EquipmentReview

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
Kind, Result = EquipmentReview.Kind, EquipmentReview.Result
OVERDUE, SOON = "vencudes", "aviat"  # ENC-029 i MAN-91: `?estat=`


ORDERS = {
    "peca": ["item__code"],
    "revisio": [by_label("kind", Kind.choices), "item__code"],
    "prevista": ["due_on"],
    "enviada": ["sent_on"],
}


class ReviewFilterForm(ListingForm):
    estat = forms.ChoiceField(
        label=gettext_lazy("Peces que vencen"), required=False,
        choices=[("", gettext_lazy("Totes")), (OVERDUE, gettext_lazy("Només les vençudes")),
                 (SOON, gettext_lazy("Només les que vencen aviat"))],
    )  # fmt: skip


class ScheduleForm(forms.Form):
    peca = forms.ModelChoiceField(
        label=gettext_lazy("Peça"), empty_label=gettext_lazy("Tria…"),
        queryset=EquipmentItem.objects.exclude(status=EquipmentItem.Status.RETIRED)
        .select_related("type"),
    )  # fmt: skip
    tipus = forms.ChoiceField(label=gettext_lazy("Tipus de revisió"), choices=Kind.choices)
    prevista = forms.DateField(
        label=gettext_lazy("Prevista el"),
        widget=dates.DateInput(gettext_lazy("Prevista el"), format="%Y-%m-%d"),
    )
    qui = forms.CharField(label=gettext_lazy("Qui la fa"), required=False, max_length=120)
    notes = forms.CharField(
        label=gettext_lazy("Notes"), required=False, widget=forms.Textarea(attrs={"rows": 2})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["peca"].label_from_instance = lambda i: f"{i.code} · {i.type.name}"


class SendForm(forms.Form):
    enviada = forms.DateField(label=gettext_lazy("Enviada el"), widget=DATE)


class CloseForm(forms.Form):
    feta = forms.DateField(label=gettext_lazy("Feta el"), widget=DATE)
    resultat = forms.ChoiceField(
        label=gettext_lazy("Resultat"), choices=Result.choices, widget=forms.RadioSelect,
        help_text=gettext_lazy("Fallida: la peça es dona de baixa i no es pot desfer."),
    )  # fmt: skip
    cost = EuroDecimalField(
        label=gettext_lazy("Cost"), required=False, min_cents=0, max_cents=999_999_999
    )
    propera = forms.DateField(
        label=gettext_lazy("Propera revisió"), required=False,
        widget=dates.DateInput(gettext_lazy("Propera revisió"), format="%Y-%m-%d"),
        help_text=gettext_lazy("Si és correcta i el tipus de material porta revisió."),
    )  # fmt: skip
    notes = forms.CharField(
        label=gettext_lazy("Notes"), required=False, widget=forms.Textarea(attrs={"rows": 2})
    )


def _require(request) -> None:
    """MT11: sense, «no trobat» (també per veure)."""
    require_perm(request, REVIEWS)
    if request.method == "POST" and not allowed(request.user, REVIEWS):
        raise Http404


def _done(name, *args):
    response = redirect(name, *args)
    response.status_code = 303  # tornar enrere no torna a enviar el formulari
    return response


@never_cache
@require_http_methods(["GET", "POST"])
def reviews_view(request):
    _require(request)
    # Aquí hi arriben dos formularis: la barra del llistat, que sempre envia l'ordre, i programar.
    scheduling = request.method == "POST" and "ordre" not in request.POST
    form = ScheduleForm(
        request.POST if scheduling else None, initial={"prevista": timezone.localdate()}
    )
    if scheduling and form.is_valid():
        data = form.cleaned_data
        try:
            review = reviews.schedule_review(
                data["peca"], kind=data["tipus"], due_on=data["prevista"], by=request.user,
                provider=data["qui"], notes=data["notes"],
            )  # fmt: skip
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Revisió programada."))
            dates.warn(request, data["prevista"])
            return _done("administration:equipment_review", review.pk)
    today = timezone.localdate()
    bar = ReviewFilterForm(
        request, search_label=gettext_lazy("Peça o tipus"), date_label=gettext_lazy("Revisió")
    )
    data = bar.filters
    due = {OVERDUE: reviews.overdue_items, SOON: reviews.soon_items}.get(
        data.get("estat"), reviews.due_items
    )(today)
    due = due.filter(between(data, "next_review_on")).select_related("type")
    pending = EquipmentReview.objects.filter(between(data, "due_on"), done_on__isnull=True)
    if text := data.get("q"):
        due = due.filter(matches(text, "code", "type__name"))
        pending = pending.filter(matches(text, "item__code", "item__type__name"))
    listing = Listing(
        request, bar, pending.select_related("item__type"), orders=ORDERS, default="prevista"
    )
    context = {"today": today, "due": due, "listing": listing, "form": form,
               "only_due": bool(data.get("estat"))}  # fmt: skip
    if scheduling:  # el formulari, amb els errors
        return render(request, "equipment/reviews.html", context)
    return listing.render("equipment/reviews.html", context)


def _post_review(request, review, send_form, close_form) -> bool:
    by = request.user
    try:
        if "envia" in request.POST:
            if not send_form.is_valid():
                return False
            reviews.send_review(review, sent_on=send_form.cleaned_data["enviada"], by=by)
            messages.success(request, _("Revisió marcada com a enviada."))
            return True
        if "tanca" in request.POST:
            if not close_form.is_valid():
                return False
            data = close_form.cleaned_data
            reviews.close_review(
                review, done_on=data["feta"], result=data["resultat"], by=by,
                cost_cents=None if data["cost"] is None else int(data["cost"] * 100),
                next_review_on=data["propera"], notes=data["notes"],
            )  # fmt: skip
            messages.success(request, _("Revisió tancada."))
            dates.warn(request, data["propera"])
            return True
    except ValidationError as error:
        (send_form if "envia" in request.POST else close_form).add_error(None, error)
    return False


@never_cache
@require_http_methods(["GET", "POST"])
def review_view(request, review_id):
    _require(request)
    review = get_object_or_404(EquipmentReview.objects.select_related("item__type"), pk=review_id)
    post = request.POST if request.method == "POST" else None
    today = timezone.localdate()
    send_form = SendForm(post if post and "envia" in post else None, initial={"enviada": today})
    close_form = CloseForm(post if post and "tanca" in post else None, initial={"feta": today})
    if post is not None and _post_review(request, review, send_form, close_form):
        return _done("administration:equipment_review", review.pk)
    review.refresh_from_db()
    context = {
        "review": review,
        "item": inventory.with_use(EquipmentItem.objects).get(pk=review.item_id),
        "cost": None if review.cost_cents is None else euros(review.cost_cents),
        "send_form": send_form,
        "close_form": close_form,
    }
    return render(request, "equipment/review.html", context)
