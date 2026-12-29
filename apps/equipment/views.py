"""Pantalles d'administració del 03 (T-M03-19 i T-M03-22). Els serveis tornen a comprovar els
permisos; sense permís, «no trobat».

- Informes de material: material més usat (MT4), revisions properes (MT11) i les activitats amb
  material per veure'n el cost (MT12, per objecte). CSV i impressió del navegador.
- Cost de material d'una activitat (MT12): per número d'inscripció, sense noms (RN-M03-09).
- Cost d'ús i preu d'ús per tipus (VC-28; ENC-151): els veu qui veu l'apartat «Material» dels
  ajustos i els canvia qui té `settings.edit.equipment.usage_rates`, amb data, nota i avís.
- Preu base per sortida dels centres (R18-06; RN-M02-61): el veu qui té AC21 i el canvia qui té
  AC22, amb data d'entrada en vigor, nota i avís. Un intent d'edició sense AC22 queda al registre.
"""

import datetime

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.activities.forms import PlacePriceForm
from apps.activities.models import Activity
from apps.core import audit
from apps.core.money import EuroField, euros, plain_euros
from apps.core.permissions import has_perm, request_permissions
from apps.core.quick_add import offer
from apps.members.roster import to_csv

from . import centre_prices, rental_charges, reports, usage_rates
from .models import DiveCentre, EquipmentAssignment, EquipmentType
from .views_centres import CENTRE
from .views_kinds import TYPE

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class PeriodForm(forms.Form):
    des_de = forms.DateField(label=gettext_lazy("Des del"), widget=DATE)
    fins_a = forms.DateField(label=gettext_lazy("Fins al"), widget=DATE)

    def clean(self):
        data = super().clean()
        if data.get("des_de") and data.get("fins_a") and data["des_de"] > data["fins_a"]:
            raise ValidationError(_("La data d'inici no pot ser posterior a la de final."))
        return data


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
        max_cents=9_999_999, help_text=gettext_lazy("El de qui s'inscriu amb el preu de no soci."),
    )  # fmt: skip
    sense_preu = forms.BooleanField(
        label=gettext_lazy("Treu-li el preu"), required=False,
        help_text=gettext_lazy("Sense preu, no es cobra."),
    )  # fmt: skip
    des_de = forms.DateField(label=gettext_lazy("Vigent des del"), widget=DATE)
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


def _csv(name, headers, rows) -> HttpResponse:
    response = HttpResponse(to_csv(headers, rows), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    return response


@never_cache
@require_GET
def reports_view(request):
    perms = request_permissions(request)
    user = request.user
    can = {
        key: has_perm(user, code, permissions=perms)
        for key, code in (("used", reports.STOCK), ("reviews", reports.REVIEWS),
                          ("costs", reports.COSTS))
    }  # fmt: skip
    if not any(can.values()):
        raise Http404
    today = timezone.localdate()
    start, end = today - datetime.timedelta(days=365), today
    form = PeriodForm(request.GET or None, initial={"des_de": start, "fins_a": end})
    if form.is_bound and form.is_valid():
        start, end = form.cleaned_data["des_de"], form.cleaned_data["fins_a"]
    context = {"can": can, "form": form, "start": start, "end": end, "today": today}
    if can["used"]:
        used = [
            {**row, "origin": EquipmentAssignment.Origin(row["origin"]).label}
            for row in reports.most_used(start, end, viewer=user)
        ]
        if request.GET.get("format") == "csv":
            return _csv(
                f"material-mes-usat-{start:%Y%m%d}-{end:%Y%m%d}.csv",
                [_("Material"), _("D'on surt"), _("Vegades")],
                [[r["type"], r["origin"], r["uses"]] for r in used],
            )
        context["used"] = used
    if can["reviews"]:
        context["reviews"] = reports.upcoming_reviews(today, viewer=user).select_related("type")
    if can["costs"]:
        with_material = EquipmentAssignment.objects.values("activity_id")
        # shortcut: les 50 activitats amb material més recents; si en calen més, paginar
        recent = Activity.objects.filter(pk__in=with_material).order_by("-starts_on", "-pk")[:50]
        context["activities"] = [
            a for a in recent if has_perm(user, reports.COSTS, a, permissions=perms)
        ]
    return render(request, "equipment/reports.html", context)


@never_cache
@require_GET
def activity_cost_view(request, activity_id):
    activity = get_object_or_404(Activity, pk=activity_id)
    cost = reports.activity_costs(activity, viewer=request.user)  # MT12 per objecte
    rows = sorted(cost.per_participant.items())
    if request.GET.get("format") == "csv":
        return _csv(
            f"cost-material-activitat-{activity.pk}.csv",
            [_("Inscripció"), _("Cost de material (€)")],
            [[pk, plain_euros(cents)] for pk, cents in rows],
        )
    context = {
        "activity": activity,
        "rows": [(pk, euros(cents)) for pk, cents in rows],
        "club": euros(cost.club_use_cents),
        "rental_cost": euros(cost.rental_cost_estimated_cents),
        "rental_price": euros(cost.rental_participant_cents),
        "rental_margin": euros(cost.rental_margin_cents),
        "negative_margin": cost.rental_margin_cents < 0,
    }
    return render(request, "equipment/activity_cost.html", context)


class CentrePriceForm(PlacePriceForm):
    """Un preu base nou per sortida d'un centre actiu (RN-M02-61), com el d'un lloc."""

    centre = forms.ModelChoiceField(
        label=gettext_lazy("Centre de busseig"),
        queryset=DiveCentre.objects.filter(active=True),
        empty_label=gettext_lazy("Tria…"),
    )
    field_order = ["centre"]


@never_cache
@require_http_methods(["GET", "POST"])
def centre_prices_view(request):
    rows = centre_prices.rows(viewer=request.user)  # «no trobat» sense AC21
    can_edit = centre_prices.can_edit(request.user)
    form = CentrePriceForm(
        request.POST or None, initial={"valid_from": timezone.localdate()} if can_edit else None
    )
    offer(request, form, centre=CENTRE)
    if request.method == "POST":
        if not can_edit:
            audit.record(
                centre_prices.EDIT_DENIED,
                actor=request.user,
                details={"permission": centre_prices.EDIT},
                request=request,
            )
            raise Http404
        if form.is_valid():
            data = dict(form.cleaned_data)
            try:
                centre_prices.set_price(
                    data.pop("centre"), by=request.user, request=request, **data
                )
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, _("Preu base desat. S'ha avisat el tresorer i la junta."))
                return redirect("administration:equipment_centre_prices")
    return render(
        request,
        "equipment/centre_prices.html",
        {
            "rows": rows,
            "has_history": any(row["history"] for row in rows),
            "can_edit": can_edit,
            "form": form,
            "today": timezone.localdate(),
        },
    )


@never_cache
@require_http_methods(["GET", "POST"])
def usage_rates_view(request):
    rows = usage_rates.rates(viewer=request.user)  # «no trobat» sense l'apartat
    can_edit = has_perm(
        request.user, usage_rates.EDIT, write=True, permissions=request_permissions(request)
    )
    form = UsageRateForm(
        request.POST or None, initial={"des_de": timezone.localdate()} if can_edit else None
    )
    offer(request, form, tipus=TYPE)
    if request.method == "POST":
        if not can_edit:
            raise Http404
        if form.is_valid():
            try:
                form.save(request.user)
            except ValidationError as error:
                form.add_error(None, error.messages)
            else:
                messages.success(request, _("Canvi desat. S'ha avisat el tresorer i la junta."))
                return redirect("administration:equipment_usage_rates")
    context = {
        "rows": rows, "can_edit": can_edit, "form": form, "charged": rental_charges.enabled(),
    }  # fmt: skip
    return render(request, "equipment/usage_rates.html", context)
