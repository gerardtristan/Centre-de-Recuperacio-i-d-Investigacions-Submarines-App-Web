"""«Factura manual» i «Rectificatives» (ENC-009 f; D-46 i D-47; P-M09-F, passos 3 i 4; MG9).

Apagades amb la facturació: mentre `billing.enabled_charge_kinds` és buit (P-02 i P-47), la
pantalla només en diu l'avís i el POST respon «no trobat». Els serveis (`issue_manual` i
`issue_rectification`) tornen a comprovar el permís, l'interruptor (la manual) i els imports. El
PDF d'una factura manual no s'obre des d'aquí: qui l'obre és la P-592. A la llista de devolucions,
cap nom: el número de la factura, la data i l'import. Sense MG9, «no trobat».

«Factures fallides» (ENC-051; P-1086 A, decisió 130) funciona també amb la facturació apagada: és
llavors quan una fallida es queda sense sortida. Tampoc no hi surt cap nom de persona: el número
intern és el que diu l'esborrat (`privacy.blockers`) i la llista de control d'un període."""

from functools import cache
from uuid import uuid4

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.charges import euros
from apps.core.permissions import has_perm, require_perm
from apps.expenses.views import _cents, _euros
from apps.members.physical_cards import shown_concept
from apps.members.roster import LIST as NAMES  # P4
from apps.treasury.models import Movement

from . import services
from .models import Invoice

MAX_LINES = 3  # shortcut: tres línies per factura; si en cal més, un formset que en pugui afegir.


class ManualForm(forms.Form):
    key = forms.UUIDField(widget=forms.HiddenInput)  # un doble clic no fa dues factures
    customer_name = forms.CharField(label=gettext_lazy("Empresa o entitat"), max_length=140)
    customer_tax_id = forms.CharField(label=gettext_lazy("NIF o CIF"), max_length=20)


class LineForm(forms.Form):
    description = forms.CharField(label=gettext_lazy("Descripció"), max_length=200, required=False)
    quantity = forms.IntegerField(label=gettext_lazy("Quantitat"), min_value=1, required=False)
    unit = _euros(gettext_lazy("Preu unitari"), required=False)

    def clean(self):
        data = super().clean()
        filled = [data.get(name) not in (None, "") for name in ("description", "quantity", "unit")]
        if any(filled) and not all(filled):
            raise ValidationError(_("Una línia porta descripció, quantitat i preu."))
        return data


LineFormSet = forms.formset_factory(LineForm, extra=MAX_LINES, max_num=MAX_LINES)


def _gate(request) -> bool:
    """MG9 o «no trobat»; torna si la facturació està activada. Apagada, cap POST."""
    require_perm(request, services.ISSUE, write=True)
    enabled = bool(services.enabled_kinds())
    if request.method == "POST" and not enabled:
        raise Http404
    return enabled


def _done(name):
    response = redirect(name)
    response.status_code = 303  # tornar enrere no torna a enviar el formulari
    return response


@never_cache
@require_http_methods(["GET", "POST"])
def manual_view(request):
    enabled = _gate(request)
    form = ManualForm(request.POST or None, initial={"key": uuid4()})
    lines = LineFormSet(request.POST or None)
    if request.method == "POST" and form.is_valid() and lines.is_valid():
        rows = [(r["description"], r["quantity"], _cents(r["unit"]))
                for r in lines.cleaned_data if r.get("description")]  # fmt: skip
        try:
            invoice = services.issue_manual(lines=rows, by=request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            if invoice.status == Invoice.Status.ISSUED:
                messages.success(request, _("Factura %(number)s emesa (%(total)s).") % {
                    "number": invoice.number, "total": euros(invoice.total_cents)})  # fmt: skip
            else:
                messages.error(request, _("El servei de facturació ha fallat: la factura queda "
                                          "«fallida» i es tornarà a demanar."))  # fmt: skip
            return _done("administration:invoice_manual")
    context = {"enabled": enabled, "form": form, "lines": lines}
    return render(request, "invoicing/manual.html", context)


def _pending_refunds():
    """Les devolucions d'un cobrament amb factura emesa que encara no tenen rectificativa."""
    invoiced = Invoice.objects.filter(
        series=Invoice.Series.ORDINARY, status=Invoice.Status.ISSUED, charge__isnull=False
    )
    done = Invoice.objects.filter(refund_movement__isnull=False).values("refund_movement")
    refunds = (
        Movement.objects.filter(kind=Movement.Kind.REFUND,
                                payment__charge__in=invoiced.values("charge"))
        .exclude(pk__in=done)
        .select_related("payment")
        .order_by("value_date", "pk")
    )  # fmt: skip
    numbers = dict(invoiced.values_list("charge_id", "number"))
    return [(refund, numbers[refund.payment.charge_id]) for refund in refunds]


def _refunds_without_invoice():
    """L-M09-08: les devolucions d'un cobrament sense factura, perquè es va cobrar abans d'activar
    la facturació. No se'n fa rectificativa. Una devolució d'abans d'activar-la no hi surt."""
    invoiced = Invoice.objects.filter(series=Invoice.Series.ORDINARY, charge__isnull=False).exclude(
        status=Invoice.Status.ABANDONED
    )
    refunds = (
        Movement.objects.filter(kind=Movement.Kind.REFUND, payment__isnull=False)
        .exclude(payment__charge__in=invoiced.values("charge"))
        .select_related("payment__charge")
        .order_by("value_date", "pk")
    )
    kinds = cache(services.enabled_kinds)  # un ajust per dia, no per devolució
    return [r for r in refunds if r.payment.charge.kind in kinds(r.value_date)]


@never_cache
@require_http_methods(["GET", "POST"])
def rectifications_view(request):
    enabled = _gate(request)
    if request.method == "POST":
        pk = request.POST.get("devolucio", "")
        refund = get_object_or_404(Movement, pk=int(pk) if pk.isdigit() else 0,
                                   kind=Movement.Kind.REFUND, payment__isnull=False)  # fmt: skip
        # Com a màxim n'hi ha una: `invoice_one_per_charge`. Les manuals no tenen càrrec.
        invoice = get_object_or_404(
            Invoice, series=Invoice.Series.ORDINARY, status=Invoice.Status.ISSUED,
            charge_id=refund.payment.charge_id,
        )  # fmt: skip
        try:
            done = services.issue_rectification(
                invoice, refund, reason=request.POST.get("motiu", ""), by=request.user
            )
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            if done.status == Invoice.Status.ISSUED:
                messages.success(request, _("Rectificativa %(number)s emesa.") % {
                    "number": done.number})  # fmt: skip
            else:
                messages.error(request, _("El servei de facturació ha fallat: la rectificativa "
                                          "queda «fallida» i es tornarà a demanar."))  # fmt: skip
        return _done("administration:invoice_rectifications")
    rows = [{"refund": r, "number": n, "amount": euros(r.amount_cents)}
            for r, n in (_pending_refunds() if enabled else [])]  # fmt: skip
    without = [{"refund": r, "amount": euros(r.amount_cents)}
               for r in (_refunds_without_invoice() if enabled else [])]  # fmt: skip
    context = {"enabled": enabled, "rows": rows, "without": without}
    return render(request, "invoicing/rectifications.html", context)


@never_cache
@require_http_methods(["GET", "POST"])
def failed_view(request):
    """Les factures fallides, i tancar-ne una com a «no s'emetrà», amb motiu; després, les que ja
    s'han tancat."""
    require_perm(request, services.ISSUE, write=True)
    if request.method == "POST":
        pk = request.POST.get("factura", "")
        invoice = get_object_or_404(Invoice, pk=int(pk) if pk.isdecimal() else 0)
        try:
            services.abandon(invoice, reason=request.POST.get("motiu", ""), by=request.user)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(
                request, _("La factura núm. intern %(pk)s no s'emetrà.") % {"pk": invoice.pk}
            )
        return _done("administration:invoice_failed")
    S = Invoice.Status
    names = has_perm(request.user, NAMES)
    invoices = Invoice.objects.filter(status__in=[S.FAILED, S.ABANDONED]).select_related("charge")
    rows = [
        {
            "invoice": invoice,
            "concept": shown_concept(invoice.charge, names)  # P-1295; la línia en porta el mateix
            if invoice.charge
            else ", ".join(line.description for line in invoice.lines.all()),
            "amount": euros(invoice.total_cents),
            "failed": invoice.status == S.FAILED,
        }
        for invoice in invoices.order_by("-status", "pk").prefetch_related("lines")  # fallides, 1r
    ]
    enabled = bool(services.enabled_kinds())
    return render(request, "invoicing/failed.html", {"enabled": enabled, "rows": rows})
