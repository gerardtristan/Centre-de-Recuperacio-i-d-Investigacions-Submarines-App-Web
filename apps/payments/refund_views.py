"""Devolucions del tresorer (ENC-002; T-M05b-13, T-M02-15 i T-M06-12; decisió 095, P-250).

«Torna els diners» d'un pagament, sense l'import omplert, ensenya primer un resum i només
«Sí, torna els diners» crida `refunds.refund` (ENC-002b), amb la clau que el servidor posa al
formulari i passa pels dos passos (tornar-lo a enviar no fa una segona devolució).
Tot el que fa sortir diners demana un codi TOTP nou, comprovat abans de cridar cap servei (decisió
096): «Sí, torna els diners» i «Fes la devolució». Cancel·lar una inscripció o una llicència només
en crea la proposta i no el demana; descartar i anul·lar un càrrec, tampoc.
«Devolucions» llista les propostes del 02 i del 06, les devolucions pendents, els càrrecs que ja
no s'han de pagar i els del material d'una inscripció cancel·lada, amb el servei comú de llistats
(ENC-121; el POST només porta la cerca); «Fes la devolució» i «Descarta» van als serveis de cada
mòdul, que tornen a comprovar permisos (AC18, LC7, B5) i regles. Les rutes demanen B5 amb edició;
sense, «no trobat». El pagador només surt amb P4 (P-247). Abans d'encendre-ho a producció: P-229 i
P-251. No crida la factura rectificativa (D-47: la facturació és apagada)."""

from operator import attrgetter
from uuid import uuid4

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Value
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from apps.accounts.security import AREA_ADMIN, WRONG_CODE, confirm_code
from apps.activities import cancellation, reinforcement
from apps.activities.models import Activity, RefundProposal
from apps.core.charges import euros
from apps.core.listing import Listing, ListingForm, between
from apps.core.models import Charge, Payment, validate_cents
from apps.core.money import EuroField
from apps.core.permissions import has_perm, permission_required
from apps.core.views.roles import CODE_USED, ConfirmForm
from apps.equipment import rental_charges
from apps.licences import services as licences
from apps.licences.models import LicenceRefundProposal
from apps.members.physical_cards import concept_field

from . import refunds
from .listings import search
from .models import RefundRequest
from .payment_admin_views import NAMES, REFERENCES
from .providers.base import ProviderError

KINDS = {  # tipus de la ruta → (model, estat obert, etiqueta, el càrrec)
    "inscripcio": (
        RefundProposal, RefundProposal.Status.PROPOSED, _("Inscripció"), attrgetter("charge"),
    ),
    "llicencia": (
        LicenceRefundProposal, LicenceRefundProposal.Status.PROPOSED, _("Llicència"),
        attrgetter("licence.charge"),
    ),
    "pendent": (
        RefundRequest, RefundRequest.Status.PENDING, _("Devolució pendent"),
        attrgetter("payment.charge"),
    ),
    "carrec": (  # P-1258: no torna diners; es casa amb la transferència bona o s'anul·la
        Charge, Charge.Status.PENDING, _("Càrrec que ja no s'ha de pagar"), lambda charge: charge,
    ),
    "material": (  # P-1396: encara es pot pagar; el tresorer decideix si l'anul·la
        Charge, Charge.Status.PENDING, _("Material d'una inscripció cancel·lada"),
        lambda charge: charge,
    ),
    "reforc": (  # P-1256: no surt a la llista; s'hi arriba des del marge de l'activitat
        Charge, Charge.Status.PENDING, _("Càrrec de reforç sense pagar"), lambda charge: charge,
    ),
}  # fmt: skip
LISTED = {  # el que surt a «Devolucions»: el camí del càrrec de cada tipus
    "inscripcio": "charge__",
    "llicencia": "licence__charge__",
    "pendent": "payment__charge__",
    "carrec": "",
    "material": "",
}
VOID_WHY = {
    "carrec": _("El pagament s'ha desfet i allò que pagava ja és cancel·lat."),
    "material": _("La inscripció s'ha cancel·lat i el material ja s'havia lliurat."),
    "reforc": _("L'alumne no l'ha pagat."),
}
REASON_HELP = _(
    "Queda al registre d'activitat. No hi posis dades personals: el càrrec ja identifica el cas."
)


def waiting(kind):
    """Les files de «Devolucions» d'un tipus: les que encara esperen una decisió."""
    if kind == "carrec":
        return refunds.charges_to_void()
    if kind == "material":
        return refunds.idle(rental_charges.left_by_ended())
    if kind == "reforc":
        return reinforcement.unpaid_charges()
    model, status, _label, _charge = KINDS[kind]
    return model.objects.filter(status=status)


def waiting_count(account) -> int:
    """Cua de feina de l'Inici del tresorer (ENC-029): les files de «Devolucions». Sense B5 amb
    edició, 0, com la llista."""
    if not has_perm(account, refunds.REFUND, write=True):
        return 0
    return sum(waiting(kind).count() for kind in LISTED)


def _done_message(obj) -> str:
    return gettext("Devolució feta: %(amount)s.") % {"amount": euros(obj.amount_cents)}


def _failed(error) -> str:
    if isinstance(error, ValidationError):
        return " ".join(error.messages)
    if isinstance(error, ProviderError):
        return gettext("El proveïdor no ha fet la devolució: queda pendent. Torna-ho a provar.")
    return str(error)


@transaction.atomic
def _already_done(**refund) -> bool:
    """Aquesta devolució ja és feta. Si un altre enviament l'està fent, n'espera el final: el
    `_complete` en té la fila bloquejada."""
    found = RefundRequest.objects.select_for_update(of=("self",)).filter(**refund).first()
    return found is not None and found.status == RefundRequest.Status.DONE


def _confirmed(request, form, charge, **refund) -> bool:
    """Decisió 096: el codi TOTP de qui torna els diners, abans de fer res. Un càrrec propi es
    rebutja primer (P-1274) i no gasta el codi. Un doble clic, tampoc: si la devolució ja és feta,
    el servei la retorna tal com és i no torna res més."""
    try:
        refunds.reject_own(charge, by=request.user)
    except refunds.RefundRejected as error:
        form.add_error(None, error)
        return False
    if _already_done(**refund):
        return True
    error = confirm_code(request, request.user, AREA_ADMIN, form.cleaned_data["code"])
    if error is not None:
        form.add_error("code" if error == WRONG_CODE else None, error)
    return error is None


class RefundForm(forms.Form):
    amount = EuroField(
        label=_("Import que es torna"),
        help_text=_("Com a màxim, el que queda per tornar."),
        validators=[validate_cents],
    )
    reason = forms.CharField(
        label=_("Motiu"), widget=forms.Textarea(attrs={"rows": 3}), help_text=REASON_HELP,
        error_messages={"required": _("Una devolució necessita el motiu.")},
    )  # fmt: skip
    code = ConfirmForm.base_fields["code"]
    key = forms.UUIDField(widget=forms.HiddenInput)


@sensitive_post_parameters("code")
@never_cache
@permission_required(refunds.REFUND, write=True)
@require_http_methods(["GET", "POST"])
def refund_view(request, payment_id):
    """La fitxa d'un pagament amb «Torna els diners» (ENC-002 a)."""
    payment = get_object_or_404(
        Payment.objects.select_related("charge__person").filter(cancellation__isnull=True),
        pk=payment_id,
    )
    done = RefundRequest.objects.filter(payment=payment).order_by("-created_at", "-pk")
    left = payment.amount_cents - sum(
        r.amount_cents for r in done if r.status != RefundRequest.Status.DISCARDED
    )
    form = RefundForm(request.POST or None, initial={"key": uuid4()})
    confirming = "confirma" in request.POST
    form.fields["code"].required = confirming  # al primer pas encara no surt
    summary = None
    data = form.cleaned_data if confirming and form.is_valid() else None
    if data and _confirmed(
        request, form, payment.charge,
        key=data["key"], payment=payment, amount_cents=data["amount"],
    ):  # fmt: skip
        try:
            refund = refunds.refund(
                payment, data["amount"], reason=data["reason"], key=data["key"], by=request.user
            )
        except (ValidationError, ProviderError) as error:
            form.add_error(None, [_failed(error), CODE_USED])
        else:
            messages.success(request, _done_message(refund))
            return redirect("administration:payments_refund", payment_id=payment.pk)
    if form.is_bound and form.errors.keys() <= {"code"}:  # amb el codi dolent, el mateix resum
        data = form.cleaned_data
        if data["amount"] > left:  # el servei ho torna a comprovar en confirmar
            form.add_error(
                "amount", gettext("La suma de les devolucions passaria de l'import cobrat.")
            )
        elif "canvia" not in request.POST:  # ENC-002b: primer el resum, res no s'ha tornat
            refunded = sum(r.amount_cents for r in done if r.status == RefundRequest.Status.DONE)
            summary = {
                "amount": euros(data["amount"]),
                "total": refunded + data["amount"] == payment.amount_cents,
            }
    context = {
        "payment": payment,
        "payer": payment.charge.person if has_perm(request.user, NAMES) else None,
        "amount": euros(payment.amount_cents),
        "left": euros(left),
        "open": left > 0 and payment.charge.status == Charge.Status.PAID,
        "done": [{"refund": r, "amount": euros(r.amount_cents)} for r in done],
        "form": form,
        "summary": summary,
    }
    return render(request, "payments/refund.html", context)


def _row(kind, obj, names):
    charge = KINDS[kind][3](obj)
    return {
        "kind": kind,
        "label": KINDS[kind][2],
        "obj": obj,
        "charge": charge,
        "amount": euros(obj.amount_cents),
        "payer": charge.person if names else None,
        "void": kind in VOID_WHY,
        "reason": VOID_WHY[kind] if kind in VOID_WHY else obj.reason,
    }


class RefundFilterForm(ListingForm):
    tipus = forms.ChoiceField(
        label=_("Tipus"),
        required=False,
        choices=[("", _("Tots")), *((kind, KINDS[kind][2]) for kind in LISTED)],
    )


# El tipus desempata: la mateixa clau pot sortir a més d'una de les taules.
REFUND_ORDERS = {"data": ["created_at", "tipus"], "import": ["amount_cents", "tipus"]}


def _found(data, *, names, references):
    """Les files dels filtres, de totes les taules juntes: el tipus, la clau i el que ordena. El
    nom del pagador i el número d'un carnet físic (P-1295) només es busquen amb P4; la referència
    d'una transferència, amb T1."""
    found = []
    for kind, path in LISTED.items():
        if data.get("tipus") in ("", None, kind):
            rows = search(
                waiting(kind)
                .filter(between(data, "created_at__date"))
                .alias(shown_concept=concept_field(path, names)),
                data.get("q"),
                "shown_concept",
                person=f"{path}person__" if names else None,
                amount="amount_cents",
                charges=(lambda pk, path=path: Q(**{f"{path}pk": pk})) if references else None,
            )
            rows = rows.order_by().annotate(tipus=Value(kind))
            found.append(rows.values("tipus", "pk", "created_at", "amount_cents"))
    return found[0].union(*found[1:], all=True)


def _rows(page, names):
    """Les files de la pàgina, amb una consulta per tipus."""
    objects = {}
    for kind, path in LISTED.items():
        if ids := [row["pk"] for row in page if row["tipus"] == kind]:
            objects[kind] = (
                KINDS[kind][0].objects.select_related(f"{path}person__member").in_bulk(ids)
            )
    return [_row(row["tipus"], objects[row["tipus"]][row["pk"]], names) for row in page]


@never_cache
@permission_required(refunds.REFUND, write=True)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-121)
def refunds_view(request):
    """La llista «Devolucions» (ENC-002 b): propostes, devolucions pendents i càrrecs que ja no
    s'han de pagar (P-1258) o del material d'una inscripció cancel·lada (P-1396)."""
    names = has_perm(request.user, NAMES)
    form = RefundFilterForm(
        request,
        search_label=_("Càrrec, import, referència o pagador")
        if names
        else _("Càrrec, import o referència"),
        date_label=_("Data"),
    )
    rows = _found(form.filters, names=names, references=has_perm(request.user, REFERENCES))
    found = Listing(request, form, rows, orders=REFUND_ORDERS, default="-data")
    context = {
        "rows": _rows(found.page, names),
        "names": names,
        "total": waiting_count(request.user),
    }
    return found.render("payments/refunds.html", context)


REASON_LABELS = {
    "fes": _("Motiu de la devolució"),
    "descarta": _("Motiu per descartar-la"),
    "anulla": _("Motiu per anul·lar-lo"),
}


class DecisionForm(forms.Form):
    reason = forms.CharField(
        label=_("Motiu"), required=False, widget=forms.Textarea(attrs={"rows": 3}),
        help_text=REASON_HELP,
        error_messages={"required": _("Cal un motiu que expliqui la decisió.")},
    )  # fmt: skip
    code = ConfirmForm.base_fields["code"]


def _decide(kind, obj, *, refund: bool, reason: str, by):
    """Crida el servei del mòdul de cada tipus; tots tornen a comprovar permisos i regles."""
    if kind in VOID_WHY:
        return refunds.void_charge(obj, reason=reason, by=by)
    if kind == "inscripcio":
        return cancellation.decide_refund(obj, approve=refund, note=reason, by=by)
    if kind == "llicencia":
        return licences.decide_refund(obj, approve=refund, note=reason, actor=by)
    if refund:  # el reintent d'una devolució pendent, amb la seva clau i el seu motiu
        return refunds.refund(obj.payment, obj.amount_cents, reason=obj.reason, key=obj.key, by=by)
    return refunds.discard(obj, reason=reason, by=by)


def _identity(kind, obj) -> dict:
    """La devolució d'una proposta o d'una devolució pendent: la seva clau i el seu càrrec."""
    key = obj.key if kind == "pendent" else obj.refund_key
    return {"key": key, "payment__charge": KINDS[kind][3](obj)}


@sensitive_post_parameters("code")
@never_cache
@permission_required(refunds.REFUND, write=True)
@require_http_methods(["GET", "POST"])
def refund_decision_view(request, kind, pk):
    """«Fes la devolució» o «Descarta» d'una proposta o d'una devolució pendent, o «Anul·la» d'un
    càrrec que ja no s'ha de pagar (P-1258), d'un reforç sense pagar (P-1256) o del material d'una
    inscripció cancel·lada (P-1396)."""
    if kind not in KINDS:
        raise Http404
    action = request.POST.get("accio")
    obj = waiting(kind).filter(pk=pk).first()
    if obj is None:  # ja no espera cap decisió: només hi arriba el doble clic de «Fes la devolució»
        obj = get_object_or_404(KINDS[kind][0], pk=pk)
        own = KINDS[kind][3](obj).person_id == request.user.person_id
        resent = action == "fes" and kind not in VOID_WHY and not own
        if not resent or not _already_done(**_identity(kind, obj)):
            raise Http404
        messages.success(request, _done_message(obj))
        return redirect("administration:payments_refunds")
    actions = ("anulla",) if kind in VOID_WHY else ("fes", "descarta")
    back = reverse("administration:payments_refunds")
    if kind == "reforc":  # RN-M02-15: s'hi ve des del marge, i s'hi torna
        activity = Activity.objects.get(enrolments__reinforcement_requests__charge=obj)
        back = reverse("administration:activity_margin", args=[activity.pk])
    form = DecisionForm(request.POST or None)
    if action in REASON_LABELS:  # abans de validar: el resum d'errors diu el motiu enviat
        form.fields["reason"].label = REASON_LABELS[action]
    refunding = action == "fes" and action in actions
    # El motiu es mira abans de gastar el codi; una devolució pendent ja té el seu.
    form.fields["reason"].required = refunding and kind != "pendent"
    form.fields["code"].required = refunding
    ready = request.method == "POST" and action in actions and form.is_valid()
    if ready and (
        not refunding
        or _confirmed(request, form, KINDS[kind][3](obj), **_identity(kind, obj))
    ):  # fmt: skip
        try:
            _decide(
                kind, obj, refund=action == "fes", reason=form.cleaned_data["reason"],
                by=request.user,
            )  # fmt: skip
        except (ValidationError, ProviderError, licences.LicenceRequestError) as error:
            form.add_error("reason", [_failed(error), CODE_USED] if refunding else _failed(error))
        else:
            done = _done_message(obj)
            if action == "descarta":
                done = gettext("Descartada. No s'ha tornat cap diner.")
            elif action == "anulla":
                done = gettext("Càrrec anul·lat. No s'ha tornat cap diner.")
            messages.success(request, done)
            return redirect(back)
    row = _row(kind, obj, has_perm(request.user, NAMES))
    context = {"row": row, "form": form, "labels": REASON_LABELS, "back": back}
    return render(request, "payments/refund_decision.html", context)
