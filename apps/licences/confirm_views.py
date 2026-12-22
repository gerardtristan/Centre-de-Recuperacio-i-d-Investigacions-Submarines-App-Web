"""Llicències «pendents de confirmar» a l'administració (T-M06-24; RN-M06-24 i 26; CA-M06-29 i
32; LC5): la llista, la confirmació en bloc de les d'any natural i posar o confirmar la data
d'una. Sense LC5, «no trobat»: ho comprova el decorador i ho tornen a comprovar els serveis.
ENC-028 (052): és la llista única; els registres de la fitxa (01) que encara no han passat al 06 hi
surten a sota, només per a qui els pot confirmar (P19 i P4), i s'envien a la ruta del 01."""

from collections import Counter

from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext_lazy, ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.models import ImportBatch
from apps.core.permissions import has_perm, request_permissions, require_perm
from apps.members import licences as member_licences

from . import imports
from .models import Licence
from .services import LicenceRequestError

URL = "administration:licences_unconfirmed"


class BulkForm(forms.Form):
    llicencies = forms.TypedMultipleChoiceField(coerce=int, required=False)
    any = forms.TypedChoiceField(label=gettext_lazy("Caduquen el 31/12 de"), coerce=int)

    def __init__(self, *args, choices, years, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["llicencies"].choices = choices
        self.fields["any"].choices = [(year, year) for year in years]


class ExpiryForm(forms.Form):
    caducitat = forms.DateField(
        label=gettext_lazy("Caduca el"),
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )


@never_cache
@require_http_methods(["GET", "POST"])
def unconfirmed_view(request):
    require_perm(request, imports.CONFIRM_EXPIRY_PERMISSION, write=True)
    licences = list(imports.unconfirmed(request.user))
    years = imports.allowed_years()
    choices = [(lic.pk, lic.pk) for lic in licences if lic.expires_on is None]
    form = BulkForm(request.POST or None, choices=choices, years=years,
                    initial={"any": years[0]})  # fmt: skip
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            count = imports.confirm_in_bulk(data["llicencies"], data["any"], actor=request.user)
        except LicenceRequestError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, ngettext(
                "Confirmada %(count)s llicència amb caducitat el 31/12/%(year)s.",
                "Confirmades %(count)s llicències amb caducitat el 31/12/%(year)s.", count,
            ) % {"count": count, "year": data["any"]})  # fmt: skip
            return redirect(URL, permanent=False)
    selected = {str(pk) for pk in form["llicencies"].value() or []}
    perms = request_permissions(request)
    records = list(imports.records_to_confirm(request.user, perms))
    context = {
        "form": form,
        "licences": licences,
        "selected": selected,
        "record_count": len(records),
        "records": [record for record in records if record.expires_on is None],
        "declared_records": [record for record in records if record.expires_on],
        "records_form": member_licences.BulkConfirmForm(initial={"year": years[0]}),
        "can_import": has_perm(request.user, imports.PERMISSION, write=True, permissions=perms),
    }
    return render(request, "licences/unconfirmed.html", context)


@never_cache
@require_http_methods(["GET", "POST"])
def confirm_view(request, licence_id):
    require_perm(request, imports.CONFIRM_EXPIRY_PERMISSION, write=True)
    licence = get_object_or_404(
        Licence.objects.select_related("person", "licence_type"),
        pk=licence_id, status=Licence.Status.ACTIVE, expiry_confirmed=False,
    )  # fmt: skip
    form = ExpiryForm(request.POST or None, initial={"caducitat": licence.expires_on})
    if request.method == "POST" and form.is_valid():
        try:
            imports.confirm_expiry(licence, form.cleaned_data["caducitat"], actor=request.user)
        except LicenceRequestError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, gettext_lazy("Caducitat confirmada."))
            return redirect(URL)
    context = {"licence": licence, "form": form, "today": timezone.localdate()}
    return render(request, "licences/confirm.html", context)


# --- Pas únic dels registres de la fitxa del 01 al 06 (ENC-012; T-M06-14; LC11) ---------------

IMPORT_URL = "administration:licences_import_m01"


class ReasonForm(forms.Form):
    motiu = forms.CharField(
        label=gettext_lazy("Motiu"), widget=forms.Textarea(attrs={"rows": 2}), max_length=500
    )


@never_cache
@require_http_methods(["GET", "POST"])
def import_m01_view(request):
    """P-M06-H (CA-M06-14): la prova (no escriu res), «Passa-les» i «Desfés» un lot, tots dos amb
    motiu. Només LC11; el servei ho torna a comprovar, i també el motiu i si el lot es pot desfer.
    Cap dada personal: els comptadors i els noms dels tipus que el 06 no coneix."""
    require_perm(request, imports.PERMISSION, write=True)
    latest = (
        ImportBatch.objects.filter(
            kind=ImportBatch.Kind.LICENCES, status=ImportBatch.Status.CONFIRMED
        )
        .order_by("-pk")
        .first()
    )  # shortcut: només es desfà l'últim lot; si mai n'hi ha més d'un, una llista de lots
    undoing = request.method == "POST" and "desfes" in request.POST
    form = ReasonForm(request.POST if request.method == "POST" and not undoing else None)
    undo_form = ReasonForm(request.POST if undoing else None, prefix="d")
    posted = undo_form if undoing else form
    if request.method == "POST" and posted.is_valid():
        reason = posted.cleaned_data["motiu"]
        try:
            if undoing:
                if latest is None or str(latest.pk) != request.POST["desfes"]:
                    raise imports.CannotUndo
                imports.undo(latest, request.user, reason=reason)
                messages.success(request, gettext_lazy("Pas desfet."))
            else:
                batch = imports.confirm(request.user, reason=reason)
                messages.success(request, ngettext(
                    "%(count)s registre passat a llicència.",
                    "%(count)s registres passats a llicències.",
                    batch.new_count,
                ) % {"count": batch.new_count})  # fmt: skip
        except LicenceRequestError as error:
            posted.add_error(None, str(error))
        else:
            response = redirect(IMPORT_URL)
            response.status_code = 303
            return response
    rows = imports.preview(request.user)
    counts = imports.summary(rows)
    unknown = Counter(row.licence_type for row in rows if row.result == imports.UNKNOWN_TYPE)
    context = {
        "form": form,
        "undo_form": undo_form,
        "counts": [
            (gettext_lazy("Noves"), counts[imports.NEW]),
            (gettext_lazy("Ja passades"), counts[imports.EXISTING]),
            (gettext_lazy("Sense caducitat"), counts[imports.NO_EXPIRY]),
            (gettext_lazy("De tipus desconegut"), counts[imports.UNKNOWN_TYPE]),
        ],
        "pending": counts[imports.NEW] + counts[imports.NO_EXPIRY],
        "unknown": sorted(unknown.items()),
        "latest": latest,
    }
    return render(request, "licences/import_m01.html", context)
