"""Pantalla de remeses de l'administració (C5 de M05b-3; B3 de M05b-4; P-M05b-E, passos 1 a 5).

- Permís B3 (`payments.remittances`) al servidor, a totes les rutes; sense, «no trobat». Rutes
  d'administració, amb TOTP. Confirmar, reenviar avisos i descarregar demanen el permís amb
  edició i són POST amb CSRF. La barra de «Remeses creades» també envia un POST, que porta l'ordre
  i només llegeix (ENC-121; `core.listing`).
- Confirmar es fa en dos passos: el primer POST mostra la previsualització i el segon la crea
  (`remittances.build_remittance`, que envia l'avís previ).
- Marcar-la enviada demana la casella «He esborrat el fitxer del dispositiu» (044). Casar
  l'abonament (T-M05b-11b; CA-T16.1): el tresorer escriu la comissió, tria una de les línies
  candidates (`remittances.candidate_lines`, tornades a comprovar al servidor) i ho confirma en
  un segon pas; liquidar també demana T4, que comprova la 04.
- Anul·lar-la (ENC-081, L-M05b-04) té pàgina pròpia: què passa amb les quotes, el fitxer i els
  avisos, el motiu i, si n'hi ha fitxer, la casella d'haver-ho comprovat al banc. Si ja no es
  pot, la pàgina diu per què i no té formulari.
- L'IBAN dels deutors, sempre emmascarat a la pantalla (P-121) i sense desxifrar. Només el
  fitxer pain.008 el porta: es genera a cada descàrrega i no es desa (RN-M05b-12).
"""

from datetime import date

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.core import dates
from apps.core.listing import Listing, ListingForm, between
from apps.core.money import EuroDecimalField
from apps.core.permissions import has_perm, permission_required, require_perm
from apps.treasury import reconciliation

from . import remittances, sepa_xml
from .listings import search
from .models import DirectDebitRemittance
from .providers.base import LiveChargesNotAllowed

MANAGE = "payments.remittances"  # B3
RECONCILE = "treasury.reconcile"  # T4: casar l'abonament és conciliar (M04-4)


ORDERS = {
    "cobrament": ["collection_date"],
    "periode": ["period"],
    "import": ["total_cents"],
}


class RemittanceForm(forms.Form):
    period = forms.CharField(
        label=gettext_lazy("Període"),
        max_length=20,
        help_text=gettext_lazy("Una etiqueta per trobar-la, per exemple «2026-12»."),  # P-230
    )
    collection_date = forms.DateField(
        label=gettext_lazy("Data de cobrament"),
        widget=dates.DateInput(gettext_lazy("Data de cobrament"), format="%Y-%m-%d"),
    )


def _too_late(earliest: date) -> str:
    return _("La data de cobrament ha de ser el %(date)s o més tard (avís previ).") % {
        "date": earliest.strftime("%d/%m/%Y")
    }


def _create(request, form):
    """Torna la remesa creada, o None amb el missatge d'error."""
    data = form.cleaned_data
    try:
        return remittances.build_remittance(data["period"], data["collection_date"], request.user)
    except LiveChargesNotAllowed:
        messages.error(request, _("Amb el nivell 1 no es pot generar cap remesa."))
    except remittances.PrenotificationTooLate:
        messages.error(request, _too_late(remittances.earliest_collection_date()))
    except remittances.EmptyRemittance:
        messages.error(request, _("No hi ha cap quota per cobrar en aquesta data."))
    return None


@never_cache
@permission_required(MANAGE)
@require_http_methods(["GET", "POST"])
def remittances_view(request):
    earliest = remittances.earliest_collection_date()
    preview = None
    searching = "ordre" in request.POST  # la barra del llistat: no crea ni previsualitza res
    if request.method == "POST" and not searching:
        require_perm(request, MANAGE, write=True)
        form = RemittanceForm(request.POST)
        if form.is_valid() and form.cleaned_data["collection_date"] < earliest:
            form.add_error("collection_date", _too_late(earliest))
        # Només es confirma la data previsualitzada: si l'han canviada, es torna a previsualitzar.
        previewed = form.is_valid() and request.POST.get("previewed") == str(
            form.cleaned_data["collection_date"]
        )
        if previewed and request.POST.get("confirm") == "1":
            remittance = _create(request, form)
            if remittance is not None:
                messages.success(request, _("Remesa creada. Els avisos previs surten per la cua."))
                dates.warn(request, remittance.collection_date)
                return redirect("administration:payments_remittance", remittance.pk)
        elif form.is_valid():
            reconciliation.refresh()  # les transferències proposades, al dia, com en crear-la
            preview = remittances.preview(form.cleaned_data["collection_date"])
    else:
        form = RemittanceForm(initial={"collection_date": earliest})
    filters = ListingForm(
        request, search_label=gettext_lazy("Període o import"), date_label=_("Cobrament")
    )
    data = filters.filters
    created = DirectDebitRemittance.objects.filter(between(data, "collection_date"))
    created = search(created, data.get("q"), "period", amount="total_cents")
    found = Listing(request, filters, created, orders=ORDERS, default="-cobrament")
    exists = DirectDebitRemittance.objects.exists()
    context = {
        "listing": found,
        "exists": exists,
        "form": form,
        "preview": preview,
        "direct_debit_members": None if exists else remittances.direct_debit_members(),
        "can_manage": has_perm(request.user, MANAGE, write=True),
        "exhausted": remittances.EXHAUSTED,  # CA-M05b-32: la proposta d'alternativa
    }
    if searching:
        return found.render("payments/remittances.html", context)
    return render(request, "payments/remittances.html", context)


@never_cache
@permission_required(MANAGE)
@require_http_methods(["GET"])
def remittance_view(request, remittance_id):
    remittance = get_object_or_404(DirectDebitRemittance, pk=remittance_id)
    return _detail(request, remittance, SettleForm(request.GET or None))


def _items(remittance):
    return (
        remittance.items.select_related("attempt__charge", "mandate__member__person")
        .select_related("mandate__bank_account")
        .defer("mandate__bank_account__iban_ciphertext")
        .order_by("mandate__member__member_number", "pk")
    )


class SentForm(forms.Form):
    file_deleted = forms.BooleanField(label=gettext_lazy("He esborrat el fitxer del dispositiu"))


class CancelForm(forms.Form):
    reason = forms.CharField(
        label=gettext_lazy("Motiu"),
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=gettext_lazy("Queda al registre d'activitat. No hi posis dades personals."),
        error_messages={"required": gettext_lazy("Cal un motiu per anul·lar la remesa.")},
    )
    not_collected = forms.BooleanField(
        label=gettext_lazy("He comprovat al banc que no n'ha abonat cap part"),
        error_messages={"required": remittances.NOT_COLLECTED_REQUIRED},
    )

    def __init__(self, *args, remittance, **kwargs):
        super().__init__(*args, **kwargs)
        if not remittance.file_hash:  # sense fitxer, no ha pogut arribar mai al banc
            del self.fields["not_collected"]


class SettleForm(forms.Form):
    fee = EuroDecimalField(
        label=gettext_lazy("Comissió del banc"),
        required=False,
        min_cents=0,
        max_cents=999_999_999,
        help_text=gettext_lazy(
            "La que el banc descompta de l'abonament; 0 si no en descompta cap."
        ),
    )

    def fee_cents(self) -> int:
        return int((self.cleaned_data.get("fee") or 0) * 100)


def _detail(request, remittance, settle_form, confirm_line=None):
    items = _items(remittance)
    can_manage = has_perm(request.user, MANAGE, write=True)
    can_settle = can_manage and has_perm(request.user, RECONCILE, write=True)
    searching = can_settle and settle_form.is_bound and settle_form.is_valid()
    context = {
        "remittance": remittance,
        "items": items,
        "without_notice": sum(1 for item in items if item.prenotified_at is None),
        "can_manage": can_manage,
        "can_settle": can_settle,
        "sent_form": SentForm(),
        "settle_form": settle_form,
        "net_cents": remittance.total_cents - (settle_form.fee_cents() if searching else 0),
        "candidates": (
            remittances.candidate_lines(remittance, settle_form.fee_cents()) if searching else None
        ),
        "confirm_line": confirm_line,
    }
    return render(request, "payments/remittance.html", context)


@never_cache
@permission_required(MANAGE, write=True)
@require_POST
def remittance_sent_view(request, remittance_id):
    remittance = get_object_or_404(DirectDebitRemittance, pk=remittance_id)
    form = SentForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Cal confirmar que has esborrat el fitxer del dispositiu."))
    else:
        try:
            remittances.mark_remittance_sent(remittance, file_deleted=True, by=request.user)
        except remittances.WrongStatus:
            messages.error(request, _("Només es marca enviada una remesa avisada amb el fitxer."))
        else:
            messages.success(request, _("Remesa marcada com a enviada al banc."))
    return redirect("administration:payments_remittance", remittance.pk)


@never_cache
@permission_required(MANAGE, write=True)
@require_http_methods(["GET", "POST"])
def remittance_cancel_view(request, remittance_id):
    remittance = get_object_or_404(DirectDebitRemittance, pk=remittance_id)
    form = CancelForm(request.POST or None, remittance=remittance)
    if request.method == "POST" and form.is_valid():
        try:
            remittances.cancel_remittance(remittance, **form.cleaned_data, by=request.user)
        except ValidationError as error:
            form.add_error(None, " ".join(error.messages))
        else:
            messages.success(
                request, _("Remesa anul·lada: les quotes es poden tornar a pagar o a domiciliar.")
            )
            return redirect("administration:payments_remittance", remittance.pk)
    context = {
        "remittance": remittance,
        "problem": remittances.cancel_problem(remittance),
        # Els que encara són a la cua no l'han rebut, i ja no el rebran.
        "notified": remittance.items.filter(prenotified_at__isnull=False)
        .exclude(prenotice_email__status__in=["queued", "deferred"])
        .count(),
        "form": form,
    }
    return render(request, "payments/remittance_cancel.html", context)


@never_cache
@permission_required(MANAGE, write=True)
@require_POST
def remittance_settle_view(request, remittance_id):
    require_perm(request, RECONCILE, write=True)
    remittance = get_object_or_404(DirectDebitRemittance, pk=remittance_id)
    form = SettleForm(request.POST)
    fee = form.fee_cents() if form.is_valid() else 0
    # La línia ha de ser una de les candidates ara mateix, no qualsevol id que arribi.
    line = remittances.candidate_lines(remittance, fee).filter(pk=request.POST.get("line")).first()
    if not form.is_valid() or line is None:
        messages.error(request, _("Aquesta línia ja no es pot casar amb la remesa."))
        return redirect("administration:payments_remittance", remittance.pk)
    if request.POST.get("confirm") != "1":
        return _detail(request, remittance, form, confirm_line=line)
    try:
        remittances.settle_remittance(remittance, line, fees_cents=fee, by=request.user)
    except (remittances.WrongStatus, ValidationError, LiveChargesNotAllowed):
        messages.error(request, _("No s'ha pogut casar l'abonament: no ha canviat res."))
    else:
        messages.success(request, _("Abonament casat: les quotes de la remesa són pagades."))
    return redirect("administration:payments_remittance", remittance.pk)


@never_cache
@permission_required(MANAGE, write=True)
@require_POST
def remittance_notices_view(request, remittance_id):
    remittance = get_object_or_404(DirectDebitRemittance, pk=remittance_id)
    try:
        pending = remittances.send_prenotifications(remittance)
    except remittances.WrongStatus:
        messages.error(request, _("Aquesta remesa està anul·lada: ja no envia avisos."))
        return redirect("administration:payments_remittance", remittance.pk)
    if pending:
        messages.error(request, _("Hi ha deutors sense adreça: cal avisar-los per una altra via."))
    else:
        messages.success(request, _("Tots els deutors tenen l'avís previ."))
    return redirect("administration:payments_remittance", remittance.pk)


FILE_ERRORS = {
    LiveChargesNotAllowed: gettext_lazy("Amb el nivell 1 no es genera cap fitxer."),
    sepa_xml.RemittanceNotReady: gettext_lazy("Només una remesa avisada té fitxer."),
    sepa_xml.NotConfigured: gettext_lazy("Falta l'identificador de creditor o el compte del club."),
    sepa_xml.InvalidFile: gettext_lazy("El fitxer no ha passat la validació: no es descarrega."),
}


@never_cache
@permission_required(MANAGE, write=True)
@require_POST
def remittance_file_view(request, remittance_id):
    remittance = get_object_or_404(DirectDebitRemittance, pk=remittance_id)
    try:
        content = sepa_xml.remittance_file(remittance, request.user)
    except sepa_xml.MandateNoLongerActive as error:
        references = ", ".join(error.args[0])
        messages.error(request, _("Hi ha mandats que ja no són actius: %s.") % references)
    except sepa_xml.CreditorChanged as error:  # T-DX-268, P-1000
        references = ", ".join(error.args[0])
        messages.error(
            request,
            _(
                "Hi ha mandats signats amb un altre identificador de creditor: %s. El fitxer no "
                "surt fins que el tresorer decideixi com es comunica el canvi al banc."
            )
            % references,
        )
    except tuple(FILE_ERRORS) as error:
        messages.error(request, FILE_ERRORS[type(error)])
    else:
        response = HttpResponse(content, content_type="application/xml")
        name = f"remesa-{remittance.pk:06d}-{sepa_xml.FILE_FORMAT}.xml"
        response["Content-Disposition"] = f'attachment; filename="{name}"'
        return response
    return redirect("administration:payments_remittance", remittance.pk)
