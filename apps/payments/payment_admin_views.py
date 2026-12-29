"""Llistat de pagaments i «a revisar» del tresorer (T-M05b-16; C de M05b-3; B6 de M05b-4).

- Permís B6 (`payments.view`) al servidor; sense, «no trobat». Ruta d'administració, amb TOTP.
  El llistat només es mira (el POST porta la cerca, ENC-120); tancar un «a revisar» demana B6 amb
  edició, POST amb CSRF i una nota.
- «A revisar» té el que avui queda marcat: els intents «a revisar» (import o càrrec que no
  quadren, duplicats i la xarxa de seguretat; CA-M05b-05, 07 i 33), les notificacions del
  proveïdor que no s'han pogut casar amb cap intent i les transferències conciliades sense rebut
  (P-137), i els càrrecs «a revisar» sense intent (P-406: la targeta guardada que no ha cobrat una
  quota). Un intent «a revisar» es tanca amb una nota (T-M05b-16b; P-82, opció per defecte):
  surt de la llista oberta i passa a «Tancats», però l'intent no canvia d'estat ni es mou cap
  diner (`reviews.close`). Un càrrec, amb «Revisada» i una nota (`reviews.close_charge_review`).
  Una notificació sense intent, igual, i surt a «Tancats» (P-378 B, `reviews.discard_event`).
- El nom del pagador només surt a qui pot consultar el llistat de socis (P4, «dades mínimes» n'hi
  ha prou; P-247). El servidor no el passa a la plantilla si no. Cap IBAN ni dada de targeta: el
  05b no en té cap.
"""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Case, OuterRef, Q, Subquery, Value, When
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.charges import MANUAL_PAYMENT, can_record_manual_payment, euros
from apps.core.listing import Listing, ListingForm, between, full_name, matches
from apps.core.models import AuditEntry, Charge, Payment, Person
from apps.core.money import parse_amount
from apps.core.permissions import has_perm, permission_required, request_permissions, require_perm
from apps.expenses.income import OTHER_INCOME
from apps.members.physical_cards import concept_field
from apps.members.roster import FEES
from apps.treasury.references import charge_of_reference

from . import manual_corrections, providers, refunds, resend, reviews
from .attempts import MAY_BE_CHARGED
from .models import (
    PaymentAttempt,
    ProviderEvent,
    ProviderEventDecision,
    ReviewClosure,
    ReviewCode,
)

VIEW = "payments.view"  # B6
NAMES = "members.list"  # P4: qui pot veure el nom del pagador (P-247)
REFERENCES = "treasury.view"  # T1: qui veu les referències de les transferències
CLOSED_SHOWN = 50  # shortcut: només els tancaments més recents; si en calen més, paginar-los
S = PaymentAttempt.Status


class AttemptFilterForm(ListingForm):
    estat = forms.ChoiceField(
        label=_("Estat"), required=False, choices=[("", _("Tots")), *S.choices]
    )


ORDERS = {
    "data": ["created_at"],
    "concepte": ["concept"],
    "import": ["amount_cents"],
}


def _found(attempts, data, *, names, references):
    """Els intents que compleixen els filtres (ENC-120). El text es busca al concepte, a l'import i
    a l'ordre del proveïdor; a la referència de la transferència, només amb T1, i al nom del
    pagador, només amb P4: sense, no troba res per aquesta via, ni pel número de soci d'un carnet
    físic, que tampoc no compta en ordenar (`concept`, P-1295)."""
    attempts = attempts.alias(concept=concept_field("charge__", names))
    attempts = attempts.filter(between(data, "created_at__date"))
    if data.get("estat"):
        attempts = attempts.filter(status=data["estat"])
    text = data.get("q")
    if not text:
        return attempts
    fields = ["concept", "provider_order_id"]
    if names:  # el nom d'una persona anonimitzada no es veu, i tampoc no es busca
        active = Q(charge__person__status=Person.Status.ACTIVE)
        payer = Case(When(active, then=full_name("charge__person__")), default=Value(""))
        attempts = attempts.alias(payer=payer)
        fields.append("payer")
    found = matches(text, *fields)
    try:
        found |= Q(amount_cents=parse_amount(text))
    except ValueError:
        pass  # no és cap import
    if references and (charge_id := charge_of_reference(text)):
        found |= Q(charge=charge_id)
    return attempts.filter(found)


def _row(attempt, names):
    return {
        "attempt": attempt,
        "amount": euros(attempt.amount_cents),
        "payer": attempt.charge.person if names else None,
    }


def _charge_rows(entries, names):
    """P-406: les files dels càrrecs «a revisar» sense intent (entrada del registre i càrrec)."""
    entries = list(entries)
    found = Charge.objects.select_related("person__member", "annual_fee").in_bulk(
        [int(e.target_id) for e in entries]
    )
    rows = []
    for entry in entries:
        charge = found[int(entry.target_id)]
        amount, payer = euros(charge.amount_cents), charge.person if names else None
        rows.append({"entry": entry, "charge": charge, "amount": amount, "payer": payer})
    return rows


def transfers_without_receipt():
    """P-137: càrrecs pagats per una transferència conciliada sense cap intent pagat, i per
    tant sense rebut. Surten de la llista quan l'intent i el rebut existeixen."""
    return (
        Charge.objects.filter(
            status=Charge.Status.PAID,
            payments__method=Payment.Method.TRANSFER,
            payments__cancellation__isnull=True,
        )
        .exclude(attempts__status=S.PAID)
        .select_related("person__member")
        .distinct()
        .order_by("-updated_at", "-pk")
    )


@permission_required(VIEW)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-120)
def payments_view(request):
    names = has_perm(request.user, NAMES)
    # Una decisió («Pagat» o «Fallit») treu l'intent d'«a revisar» a la mateixa transacció: tot
    # intent «a revisar» és obert. Els tancats «sense decisió» (T-M05b-16b) hi surten marcats.
    latest = ReviewClosure.objects.filter(attempt=OuterRef("pk")).order_by("-closed_at", "-pk")
    # ENC-002: el pagament vigent del càrrec, per a «Torna els diners».
    live = Payment.objects.filter(charge=OuterRef("charge"), cancellation__isnull=True)
    attempts = PaymentAttempt.objects.select_related(
        "charge__person__member", "charge__annual_fee"
    ).annotate(
        closure_outcome=Subquery(latest.values("outcome")[:1]),
        live_payment=Subquery(live.order_by("-pk").values("pk")[:1]),
    )
    review = [_row(a, names) for a in attempts.filter(status=S.TO_REVIEW).order_by("-updated_at")]
    can_close = has_perm(request.user, VIEW, write=True)
    closures = ReviewClosure.objects.select_related(
        "attempt__charge__person__member", "closed_by__person"
    )
    closed = [
        {**_row(c.attempt, names), "closure": c}
        for c in closures.order_by("-closed_at", "-pk")[:CLOSED_SHOWN]
    ]
    # La nota és text lliure: només amb P4 o a qui pot tancar (B6 amb edició); la resta, «—».
    decisions = ProviderEventDecision.objects.select_related("event", "decided_by__person")
    closed_events = [
        {**_event_row(d.event), "closure": d}
        for d in decisions.order_by("-decided_at", "-pk")[:CLOSED_SHOWN]
    ]
    for rows in (closed, closed_events):
        notes = _notes([row["closure"] for row in rows]) if names or can_close else {}
        for row in rows:
            row["note"] = notes.get(str(row["closure"].pk), "")
    # Les «error» no: la xarxa de seguretat les torna a provar (T-M05b-05).
    events = reviews.open_events()
    receipts = [
        {"charge": c, "amount": euros(c.amount_cents), "payer": c.person if names else None}
        for c in transfers_without_receipt()
    ]
    charge_reviews = _charge_rows(reviews.open_charge_reviews(), names)
    # P-1112 (126): «Registra un pagament a mà» a cada càrrec pendent, només amb M14. És un
    # ajut: la ruta torna a demanar M14 (i P10 si és una quota) i el servei, les guardes.
    perms = request_permissions(request)
    can_manual = has_perm(request.user, MANUAL_PAYMENT, write=True, permissions=perms)
    with_fees = has_perm(request.user, FEES, permissions=perms)
    can_refund = has_perm(request.user, refunds.REFUND, write=True, permissions=perms)  # B5

    def manual(charge, attempt=None):
        return bool(
            can_manual
            and can_record_manual_payment(request.user, charge, permissions=perms)
            and (with_fees or getattr(charge, "annual_fee", None) is None)
            # Un intent que potser ja cobra el càrrec ho bloquejaria la guarda de la ruta; una
            # transferència només anunciada, no (P-1266; `attempts.waiting_transfers`).
            and (
                attempt is None
                or attempt.status not in MAY_BE_CHARGED
                or (attempt.status, attempt.method) == (S.IN_PROGRESS, "transfer")
            )
        )

    for row in charge_reviews:
        row["manual"] = manual(row["charge"])

    corrections = manual_corrections.enabled()  # ENC-017 (P-333, D2): apagat

    def revert(attempt):
        """ENC-017: «Anul·la el pagament a mà» d'un intent a mà pagat; la ruta ho torna a
        comprovar tot."""
        charge = attempt.charge
        return bool(
            corrections
            and can_manual
            and attempt.method == PaymentAttempt.Method.MANUAL
            and _paid(attempt)
            and charge.person_id != request.user.person_id
            and has_perm(request.user, MANUAL_PAYMENT, charge, write=True, permissions=perms)
            and (with_fees or getattr(charge, "annual_fee", None) is None)
        )

    references = has_perm(request.user, REFERENCES, permissions=perms)
    form = AttemptFilterForm(
        request,
        search_label=_("Concepte, import, referència o pagador")
        if names
        else _("Concepte, import o referència"),
        date_label=_("Data"),
    )
    listed = _found(attempts, form.filters, names=names, references=references)
    found = Listing(request, form, listed, orders=ORDERS, default="-data")
    context = {
        "names": names,
        "review": review,
        "charge_reviews": charge_reviews,
        "closed": closed,
        "closed_total": closures.count(),
        "closed_shown": CLOSED_SHOWN,
        "closed_events": closed_events,
        "closed_events_total": decisions.count(),
        "can_close": can_close,
        "can_resend": has_perm(request.user, resend.RESEND, write=True, permissions=perms),  # B7
        "event_actions": reviews.event_actions_enabled(),  # P-935 (D2): apagat
        "events": [_event_row(e) for e in events],
        "receipts": receipts,
        "rows": [
            {
                **_row(a, names),
                "manual": manual(a.charge, a),
                "refund": can_refund and _paid(a),
                "revert": revert(a),
            }
            for a in found.page
        ],
        "actions": can_close or can_manual or can_refund,
    }
    return found.render("payments/payments.html", context)


def _paid(attempt) -> bool:
    """Un intent pagat d'un càrrec que continua «pagat»: se'n pot tornar el pagament."""
    return bool(
        attempt.status == S.PAID
        and attempt.charge.status == Charge.Status.PAID
        and attempt.live_payment
    )


def _event_row(event):
    return {
        "event": event,
        "amount": euros(event.amount_cents) if event.amount_cents is not None else "",
        "provider": providers.NAMES.get(event.provider_code, event.provider_code),
        "type": providers.STATUS_LABELS.get(event.event_type, event.event_type),
    }


def _notes(closures) -> dict[str, str]:
    """{tancament: nota}, de l'entrada del registre (`reviews.close`, `discard_event`)."""
    if not closures:
        return {}
    entries = AuditEntry.objects.filter(
        action__in=[reviews.CLOSED, reviews.EVENT_DISCARDED, reviews.EVENT_LINKED],
        target_type=closures[0]._meta.label_lower,
        target_id__in=[str(closure.pk) for closure in closures],
    )
    return dict(entries.values_list("target_id", "reason"))


OUTCOME_LABELS = {
    ReviewClosure.Outcome.PAID: _("Pagat: el proveïdor l'ha cobrat. Es registra el pagament."),
    ReviewClosure.Outcome.FAILED: _("Fallit: no s'ha cobrat. No es mou cap diner."),
}


class CloseForm(forms.Form):
    def __init__(self, *args, can_pay=True, **kwargs):
        super().__init__(*args, **kwargs)
        if not can_pay:  # sense M14, «Pagat» no es pot triar (el servidor també ho comprova)
            self.fields["outcome"].choices = [
                c for c in self.fields["outcome"].choices if c[0] != ReviewClosure.Outcome.PAID
            ]

    # P0-6b: arriba del botó que es prem («Marca com a pagat» o «Marca com a fallit»).
    outcome = forms.ChoiceField(
        label=_("Què ha passat"),
        choices=[(o.value, OUTCOME_LABELS[o]) for o in ReviewClosure.OUTCOMES],
        error_messages={"required": _("Tria si s'ha pagat o ha fallat.")},
    )
    note = forms.CharField(
        label=_("Nota"),
        max_length=reviews.MAX_NOTE,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=_(
            "Què has comprovat i què se n'ha fet (per exemple, «devolució feta des del "
            "proveïdor»). Queda al registre d'activitat. No hi posis dades personals: el número "
            "de càrrec ja identifica el cas."
        ),
        error_messages={"required": _("Cal una nota per tancar-lo.")},
    )


@never_cache
@permission_required(VIEW, write=True)
@require_http_methods(["GET", "POST"])
def review_close_view(request, attempt_id):
    """Pàgina de confirmació i decisió d'un intent «a revisar» (T-M05b-16b i 16c)."""
    attempt = get_object_or_404(
        PaymentAttempt.objects.select_related("charge__person"), pk=attempt_id, status=S.TO_REVIEW
    )
    can_pay = reviews.can_record_paid(request.user, attempt.charge)
    form = CloseForm(request.POST or None, can_pay=can_pay)
    if request.method == "POST" and form.is_valid():
        outcome = form.cleaned_data["outcome"]
        try:
            reviews.close(attempt, outcome=outcome, note=form.cleaned_data["note"], by=request.user)
        except reviews.NotClosable:
            messages.error(request, gettext("Aquest intent ja està tancat."))
        except reviews.PaidRefused as refused:
            form.add_error("outcome", str(refused))
        else:
            done = {
                ReviewClosure.Outcome.PAID: gettext(
                    "Intent tancat com a pagat: s'ha registrat el pagament."
                ),
                ReviewClosure.Outcome.FAILED: gettext(
                    "Intent tancat com a fallit. No s'ha mogut cap diner."
                ),
            }
            messages.success(request, done[outcome])
            return redirect("administration:payments_list")
        if not form.errors:
            return redirect("administration:payments_list")
    context = {"row": _row(attempt, has_perm(request.user, NAMES)), "form": form}
    context["can_pay"] = can_pay
    # MAN-64: abans de «Fallit», tornar o apuntar els diners. Els de l'intent no són cap `Payment`:
    # es tornen al proveïdor o s'apunten com un altre ingrés (MG4).
    context["other_amount"] = attempt.review_code == ReviewCode.AMOUNT
    context["can_add_income"] = has_perm(request.user, OTHER_INCOME, write=True)
    # P0-6b: el que ha notificat el proveïdor per a l'ordre, al costat del que s'esperava.
    notified = _notified(attempt)
    context["notified"] = notified
    if notified and notified.amount_cents is not None:
        context["notified_amount"] = euros(notified.amount_cents)
    return render(request, "payments/review_close.html", context)


def _notified(attempt):
    """La notificació més recent de l'ordre de l'intent (com la casa `processing`: proveïdor i
    ordre), o `None` si no n'hi ha cap (per exemple, la xarxa de seguretat l'ha consultada)."""
    if not attempt.provider_order_id:
        return None
    return (
        ProviderEvent.objects.filter(
            provider_code=attempt.provider_code, order_id=attempt.provider_order_id
        )
        .order_by("-received_at", "-pk")
        .first()
    )


class ChargeReviewForm(forms.Form):
    note = forms.CharField(
        label=_("Nota"),
        max_length=reviews.MAX_NOTE,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=_(
            "Què has comprovat i què se n'ha fet. Queda al registre d'activitat. No hi posis "
            "dades personals: el número de càrrec ja identifica el cas."
        ),
        error_messages={"required": _("Cal una nota per tancar-lo.")},
    )


@never_cache
@permission_required(VIEW, write=True)
@require_http_methods(["GET", "POST"])
def charge_review_close_view(request, entry_id):
    """P-406: confirmació i «Revisada» d'un càrrec «a revisar» sense intent. No mou diners."""
    entry = get_object_or_404(reviews.open_charge_reviews(), pk=entry_id)
    form = ChargeReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            reviews.close_charge_review(entry, note=form.cleaned_data["note"], by=request.user)
        except reviews.NotClosable:
            messages.error(request, gettext("Aquest càrrec ja està revisat."))
        else:
            messages.success(request, gettext("Càrrec revisat. No s'ha mogut cap diner."))
        return redirect("administration:payments_list")
    [row] = _charge_rows([entry], has_perm(request.user, NAMES))
    return render(request, "payments/charge_review_close.html", {"row": row, "form": form})


REASON_HELP = _(
    "Què has comprovat al proveïdor. Queda al registre d'activitat. No hi posis dades personals: "
    "l'ordre ja identifica el cas."
)


class EventLinkForm(forms.Form):
    charge = forms.IntegerField(
        label=_("Número de càrrec"),
        min_value=1,
        error_messages={"required": _("Escriu el número del càrrec.")},
    )
    # P-1006 B: sense cap opció triada d'entrada; el tresorer el veu al portal del proveïdor.
    method = forms.ChoiceField(
        label=_("Com s'ha cobrat"),
        choices=[(method.value, method.label) for method in reviews.LINK_METHODS],
        widget=forms.RadioSelect,
        help_text=_("Mira-ho al portal del proveïdor: el pagament consta amb aquest mètode."),
        error_messages={
            "required": _("Tria si s'ha cobrat amb targeta o amb Bizum."),
            "invalid_choice": _("Tria si s'ha cobrat amb targeta o amb Bizum."),
        },
    )
    reason = forms.CharField(
        label=_("Motiu"),
        max_length=reviews.MAX_NOTE,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=REASON_HELP,
        error_messages={"required": _("Cal un motiu per lligar-la.")},
    )


class EventDiscardForm(forms.Form):
    reason = forms.CharField(
        label=_("Nota"),
        max_length=reviews.MAX_NOTE,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=REASON_HELP,
        error_messages={"required": _("Cal una nota per tancar-la.")},
    )


@never_cache
@permission_required(VIEW, write=True)
@require_http_methods(["GET", "POST"])
def event_review_view(request, event_id):
    """Tancar una notificació sense intent amb una nota (P-378 B, decisió 131), que no mou diners.
    Lligar-la a un càrrec (P-935 A, decisió 120, provisional) demana l'interruptor encès i M14;
    si no, «no trobat». Els serveis tornen a comprovar els permisos i les guardes."""
    event = get_object_or_404(reviews.open_events(), pk=event_id)
    linking = reviews.event_actions_enabled()
    can_link = linking and has_perm(request.user, MANUAL_PAYMENT, write=True)
    action = request.POST.get("accio")
    if action == "lliga" and not can_link:
        raise Http404
    link = EventLinkForm(request.POST if action == "lliga" else None, prefix="lliga")
    discard = EventDiscardForm(request.POST if action == "descarta" else None, prefix="descarta")
    try:
        if action == "lliga" and link.is_valid():
            data = link.cleaned_data
            charge = Charge.objects.filter(pk=data["charge"]).first()
            if charge is None:
                link.add_error("charge", gettext("No hi ha cap càrrec amb aquest número."))
            else:
                if getattr(charge, "annual_fee", None) is not None:
                    require_perm(request, FEES)  # com el pagament a mà d'una quota
                reviews.link_event(
                    event, charge, reason=data["reason"], method=data["method"], by=request.user
                )
                messages.success(
                    request, gettext("Notificació lligada: s'ha registrat el pagament del càrrec.")
                )
                return redirect("administration:payments_list")
        elif action == "descarta" and discard.is_valid():
            reviews.discard_event(event, reason=discard.cleaned_data["reason"], by=request.user)
            messages.success(request, gettext("Notificació tancada. No s'ha mogut cap diner."))
            return redirect("administration:payments_list")
    except reviews.NotClosable:
        messages.error(request, gettext("Aquesta notificació ja està lligada o tancada."))
        return redirect("administration:payments_list")
    except reviews.PaidRefused as refused:
        link.add_error("charge", str(refused))
    context = {"row": _event_row(event), "link": link, "discard": discard, "can_link": can_link}
    context["linking"] = linking
    context["form"] = link if action == "lliga" else discard  # el resum d'errors (Errata)
    return render(request, "payments/event_review.html", context)


class ManualRevertForm(forms.Form):
    reason = forms.CharField(
        label=_("Motiu"),
        max_length=reviews.MAX_NOTE,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=_(
            "Quin error es corregeix. Queda al registre d'activitat i al rebut anul·lat. No hi "
            "posis dades personals: el número de càrrec ja identifica el cas."
        ),
        error_messages={"required": _("Cal un motiu per anul·lar el pagament.")},
    )


@never_cache
@permission_required(MANUAL_PAYMENT, write=True)
@require_http_methods(["GET", "POST"])
def manual_revert_view(request, payment_id):
    """ENC-017 (P-333 A): anul·lar amb motiu un pagament registrat a mà per error. Interruptor
    apagat, un pagament que no és a mà o una quota sense P10: «no trobat». El servei torna a
    comprovar M14 amb el càrrec, el motiu, l'estat i que no estigui ja anul·lat."""
    if not manual_corrections.enabled():
        raise Http404
    payment = get_object_or_404(
        Payment.objects.select_related("charge__person", "charge__annual_fee"),
        pk=payment_id,
        method=Payment.Method.MANUAL,
    )
    charge = payment.charge
    if getattr(charge, "annual_fee", None) is not None:
        require_perm(request, FEES)  # com el registre a mà d'una quota
    form = ManualRevertForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            manual_corrections.revert(payment, reason=form.cleaned_data["reason"], by=request.user)
        except ValidationError as error:
            form.add_error(None, " ".join(error.messages))
        else:
            messages.success(
                request,
                gettext(
                    "Pagament anul·lat: el càrrec torna a estar pendent, l'ingrés té el seu "
                    "contramoviment i el rebut queda anul·lat."
                ),
            )
            return redirect("administration:payments_list")
    context = {
        "payment": payment,
        "charge": charge,
        "payer": charge.person if has_perm(request.user, NAMES) else None,
        "amount": euros(payment.amount_cents),
        "open": charge.status == Charge.Status.PAID and not hasattr(payment, "cancellation"),
        "form": form,
    }
    return render(request, "payments/manual_revert.html", context)
