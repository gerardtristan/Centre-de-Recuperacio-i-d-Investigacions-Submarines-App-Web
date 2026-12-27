"""Decidir un intent «a revisar» (T-M05b-16b i 16c; 097, P-82 opció C; B6 amb edició, P-377).

El tresorer en tria el resultat amb una nota obligatòria:
- **Pagat** (RN-M05b-03: «a revisar → pagat»): el proveïdor l'ha cobrat. Es registra el
  pagament com ho fa una notificació (`processing.pay`: pagament, ingrés, rebut i, si és una
  quota, l'avís al 01). Demana també M14 (pagament a mà) i les seves guardes: el càrrec pendent i
  no és seu, cap altre intent que el pugui cobrar, i que l'import quadri (CA-M05b-05); si no, es
  rebutja (mai dos pagaments ni un import que no s'ha cobrat). Una transferència només anunciada
  queda abandonada; si l'extracte ja la porta, abans es decideix a la conciliació (ENC-112).
- **Fallit** («a revisar → fallit»): no s'ha cobrat, o s'ha cobrat un altre import, que el tresorer
  ja ha tornat o apuntat (MAN-64). No es mou cap diner. El pagador rep l'avís que el pot tornar a
  pagar, i el termini de la inscripció torna a comptar sencer (RN-M05b-04).

Queda una fila nova (`ReviewClosure`: qui, quan i el resultat) i l'entrada al registre d'activitat
amb la nota, sobre el tancament (`privacy.audit_targets`: l'esborrat RGPD del pagador la
substitueix per la referència). El canvi d'estat de l'intent porta un motiu fix, sense la nota.

Un càrrec «a revisar» sense intent (P-406: la targeta guardada que no arriba a cobrar una quota) és
una entrada del registre sobre el càrrec (`processing.TO_REVIEW`). Es tanca amb una nota afegint-ne
una altra sobre la primera (`CHARGE_CLOSED`): no s'esborra ni es canvia res.

Una notificació «a revisar» sense intent es tanca amb una nota (P-378 B, decisió 131): queda
descartada, no mou cap diner i surt a «Tancats». Només amb l'interruptor `EVENT_ACTIONS` encès
(P-935 A, decisió 120, provisional; T-DX-266) també es pot lligar a un càrrec, si és un cobrament
del mateix import (M14 i les guardes del pagament a mà). Lligar-la
(P-1001, resposta del propietari del 17/12/2026: el compte de trànsit del proveïdor) obre l'intent
de l'ordre notificada i el paga com una notificació (`processing.pay`): l'ingrés va al trànsit del
proveïdor i la liquidació el troba per l'ordre i el passa al banc. La notificació no diu si va ser
targeta o Bizum: el tresorer ho tria en lligar-la (P-1006 B, resposta del propietari del 18/12/2026;
T-DX-266b). Una decisió per notificació (`ProviderEventDecision`)."""

from contextlib import suppress

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.accounts.invitations import has_active_personal_account
from apps.core import audit, business_settings, charges, guest_links, mail, notices
from apps.core.charges import MANUAL_PAYMENT
from apps.core.models import AuditEntry, Charge, Payment
from apps.core.permissions import has_perm
from apps.members import recipients
from apps.treasury import reconciliation

from . import attempts, checkout, processing, returns
from .models import PaymentAttempt, ProviderEvent, ProviderEventDecision, ReviewClosure, ReviewCode
from .providers.base import ORDER_METHODS, PAID

VIEW = "payments.view"  # B6
CLOSED = "payments.review_closed"
CHARGE_CLOSED = "payments.charge_review_closed"  # P-406
CHARGE, ENTRY = Charge._meta.label_lower, AuditEntry._meta.label_lower
EVENT_ACTIONS = "payments.unmatched_notification_actions_enabled"  # P-935 (D2): apagat
EVENT_LINKED = "payments.unmatched_event_linked"
EVENT_DISCARDED = "payments.unmatched_event_discarded"
PAY_AGAIN = "torna-a-pagar"  # P-1267 (A)
MAX_NOTE = 500
PAYER_LINK = audit.system("payments-review")  # l'enllaç nou del convidat (M5 no és del tresorer)
# P-1006 B: els mètodes que passen pel proveïdor i entren al seu trànsit (RN-T08).
LINK_METHODS = tuple(PaymentAttempt.Method(method) for method in ORDER_METHODS)
S = PaymentAttempt.Status
OUTCOME = ReviewClosure.Outcome


class NotClosable(Exception):
    """L'intent o el càrrec ja no és «a revisar» (ja s'ha decidit o tancat)."""


class PaidRefused(Exception):
    """«Pagat» no es pot triar; el missatge diu per què."""


def close(attempt: PaymentAttempt, *, outcome: str, note: str, by) -> ReviewClosure:
    if not has_perm(by, VIEW, write=True):
        raise Http404
    if outcome not in ReviewClosure.OUTCOMES:  # «sense decisió» no es tria
        raise ValueError(_("Tria si s'ha pagat o ha fallat."))
    note = _note(note)
    enrolment = None
    if outcome == OUTCOME.PAID:
        reconciliation.refresh()  # abans de bloquejar el càrrec, com `attempts.uncollectable`
    with transaction.atomic():
        if outcome == OUTCOME.FAILED:
            from apps.activities.deadlines import restart_payment_window  # el 02 importa el 05b

            # Abans que el càrrec, com la cua dels terminis: no s'esperen l'un a l'altre.
            enrolment = restart_payment_window(attempt.charge_id)
        # El càrrec i després l'intent, en el mateix ordre que `processing.settle`.
        charge = Charge.objects.select_for_update().get(pk=attempt.charge_id)
        locked = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
        if locked.status != S.TO_REVIEW:
            raise NotClosable
        if outcome == OUTCOME.PAID:
            _check_paid(locked, charge, by)
        closure = ReviewClosure.objects.create(
            attempt=locked, outcome=outcome, review_reason=locked.review_reason, closed_by=by
        )
        reason = _("Decisió de la revisió (tancament %(id)s)") % {"id": closure.pk}
        if outcome == OUTCOME.PAID:
            processing.pay(
                locked,
                charge,
                by=by,
                status=S.PAID,
                reference=locked.provider_order_id,
                reason=reason,
                origin=Payment.Origin.TREASURER_DECISION,  # T-M05b-30
            )
        else:
            attempts.transition(locked, S.FAILED, by=by, reason=reason)
            _tell_payer(locked, charge, enrolment)
        details = {"attempt": locked.pk, "outcome": outcome}
        audit.record(CLOSED, actor=by, target=closure, reason=note, details=details)
    return closure


def _tell_payer(attempt, charge, enrolment) -> None:
    """RN-M05b-04 (decisions 132 i 133): la pantalla li deia que l'avisaríem. La safata i un sol
    correu: el del termini de la inscripció, el de la targeta guardada o, per a la resta, el de la
    P-1267; a qui no té compte, un enllaç de convidat nou. Res si encara no toca pagar: un altre
    intent en curs o «a revisar», el càrrec ja pagat o allò que pagava, cancel·lat. Amb un altre
    import cobrat (MAN-64), cap text no diu que no s'ha cobrat."""
    from apps.activities.notifications import notify_payment

    if not checkout.can_ask_to_pay(charge):
        return
    other_amount = attempt.review_code == ReviewCode.AMOUNT
    if other_amount:
        text = _(
            "El pagament de «%(concept)s» va arribar amb un import diferent del que tocava. El "
            "tresorer ja l'ha revisat: pots pagar l'import correcte."
        )
    else:
        text = _("Hem revisat el pagament de «%(concept)s»: no s'ha cobrat.")
    if not has_active_personal_account(charge.person):
        with suppress(ValidationError):  # sense correu de contacte: la decisió val igualment
            guest_links.create(charge.person, charge, by=PAYER_LINK)
        return
    notices.create_for_person(
        charge.person,
        _("Ja pots tornar a pagar"),
        text % {"concept": charge.concept},
        url=reverse("payments:charge", args=[charge.pk]),
    )
    if enrolment is not None:
        notify_payment(enrolment, again=True)
    elif attempt.method == PaymentAttempt.Method.SAVED_CARD and not other_amount:
        returns.send_alternative(charge, new_mandate=False, saved_card=True)
    elif to := recipients.email_for(charge.person):
        context = {
            "concept": charge.concept,
            "amount": charges.euros(charge.amount_cents),
            "link": settings.PUBLIC_SITE_URL + reverse("payments:charge", args=[charge.pk]),
            "other_amount": other_amount,
        }
        mail.queue_email(PAY_AGAIN, to=to, person=charge.person, context=context)


def _note(note) -> str:
    note = (note or "").strip()
    if not note:
        raise ValueError(_("Cal una nota per tancar-lo."))
    if len(note) > MAX_NOTE:
        raise ValueError(_("La nota no pot passar de %(max)s caràcters.") % {"max": MAX_NOTE})
    return note


def open_charge_reviews():
    """Les entrades «a revisar» sobre un càrrec (sense intent) que ningú no ha tancat, de la més
    recent a la més antiga. Una per càrrec, targeta i motiu (`processing.saved_card_outcome`)."""
    # shortcut: la llista dels tancats es llegeix sencera; si en són milers, una subconsulta.
    closed = AuditEntry.objects.filter(action=CHARGE_CLOSED, target_type=ENTRY)
    return (
        AuditEntry.objects.filter(action=processing.TO_REVIEW, target_type=CHARGE)
        .exclude(pk__in=[int(pk) for pk in closed.values_list("target_id", flat=True)])
        .order_by("-created_at", "-pk")
    )


def close_charge_review(entry: AuditEntry, *, note: str, by) -> None:
    """P-406: el tresorer dona per revisat un càrrec «a revisar» sense intent, amb una nota. No
    mou cap diner ni canvia el càrrec. L'entrada nova és sobre la que tanca: l'esborrat RGPD del
    pagador en substitueix la nota (`privacy.audit_targets`)."""
    if not has_perm(by, VIEW, write=True):
        raise Http404
    note = _note(note)
    with transaction.atomic():
        charge = Charge.objects.select_for_update().get(pk=entry.target_id)  # un sol tancament
        if not open_charge_reviews().filter(pk=entry.pk).exists():
            raise NotClosable
        details = {"charge": charge.pk}
        audit.record(CHARGE_CLOSED, actor=by, target=entry, reason=note, details=details)


def can_record_paid(account, charge) -> bool:
    """«Pagat» registra un pagament: a més de B6 amb edició, cal M14 (pagament a mà)."""
    return has_perm(account, MANUAL_PAYMENT, charge, write=True)


def _check_paid(attempt, charge, by) -> None:
    """M14 i les guardes del pagament a mà (P-12; `charges.check_manual_payment`, la mateixa
    llista, també per a la transferència anunciada), i l'import: mai dos pagaments ni un import que
    no s'ha cobrat."""
    if not can_record_paid(by, charge):
        raise Http404
    if charge.status != Charge.Status.PENDING:
        raise PaidRefused(
            _(
                "El càrrec ja no és pendent: no es pot registrar un altre pagament. Si el "
                "proveïdor l'ha cobrat, tria «Fallit» i fes-ne la devolució."
            )
        )
    if attempt.review_code == ReviewCode.AMOUNT:
        raise PaidRefused(
            _(
                "L'import cobrat no és el del càrrec: no es pot donar per pagat. Torna o apunta "
                "abans aquells diners i, després, tria «Fallit»."
            )
        )
    try:
        charges.check_manual_payment(charge, by, deciding=attempt)
    except ValidationError as error:
        raise PaidRefused(" ".join(error.messages)) from None


def event_actions_enabled() -> bool:
    return bool(business_settings.get(EVENT_ACTIONS))


def open_events():
    """Les notificacions «a revisar» sense intent que ningú no ha lligat ni descartat."""
    return ProviderEvent.objects.filter(
        result=ProviderEvent.Result.TO_REVIEW, decision__isnull=True
    ).order_by("-received_at", "-pk")


def _lock_open(event, by) -> ProviderEvent:
    """Amb B6 i edició; la notificació bloquejada i encara oberta (dos clics alhora: el segon
    espera i la troba decidida)."""
    if not has_perm(by, VIEW, write=True):
        raise Http404
    locked = ProviderEvent.objects.select_for_update().get(pk=event.pk)
    if not open_events().filter(pk=locked.pk).exists():
        raise NotClosable
    return locked


def link_event(event, charge, *, reason: str, method: str, by) -> ProviderEventDecision:
    """«Lliga-la a un càrrec»: amb l'interruptor encès (si no, «no trobat»), M14 i les guardes del
    pagament a mà (càrrec pendent i no seu,
    cap altre intent que el pugui cobrar), només si la notificació és un cobrament del mateix
    import i moneda amb una referència del proveïdor. El càrrec es paga com amb una notificació:
    intent amb el mètode que tria el tresorer (targeta o Bizum, P-1006 B), pagament, ingrés al
    trànsit del proveïdor i rebut (P-1001). Tot o res."""
    if not event_actions_enabled():
        raise Http404
    reason = _note(reason)
    if method not in LINK_METHODS:
        raise ValueError(_("Tria si s'ha cobrat amb targeta o amb Bizum."))
    reconciliation.refresh()  # abans de bloquejar el càrrec, com `close`
    with transaction.atomic():
        locked = _lock_open(event, by)
        if not can_record_paid(by, charge):
            raise Http404
        charge = Charge.objects.select_for_update().get(pk=charge.pk)
        if locked.event_type != PAID:
            raise PaidRefused(_("Només es lliga una notificació de pagament cobrat («Pagat»)."))
        if (locked.amount_cents, locked.currency) != (charge.amount_cents, charge.currency):
            raise PaidRefused(_("L'import notificat no és el del càrrec: no es pot lligar."))
        # La liquidació el troba per l'ordre (o la transacció): sense, es quedaria al trànsit.
        order = locked.order_id or locked.transaction_id
        if not order:
            raise PaidRefused(
                _("La notificació no porta cap referència del proveïdor: no es pot lligar.")
            )
        try:
            charges.check_manual_payment(charge, by)
        except ValidationError as error:
            raise PaidRefused(" ".join(error.messages)) from None
        # Targeta o Bizum, tots dos entren al mateix trànsit (RN-T08); el mètode, al pagament.
        attempt = attempts.create_attempt(charge, method)
        attempt = attempts.transition(attempt, S.IN_PROGRESS, by=by)
        attempt.provider_code, attempt.provider_order_id = locked.provider_code, order
        attempt.provider_transaction_id = locked.transaction_id
        fields = ["provider_code", "provider_order_id", "provider_transaction_id", "updated_at"]
        attempt.save(update_fields=fields)
        payment = processing.pay(
            attempt,
            charge,
            by=by,
            status=PAID,
            reference=order,
            reason=_("Notificació %(id)s lligada a mà a un càrrec") % {"id": locked.pk},
            origin=Payment.Origin.TREASURER_DECISION,
        )
        decision = ProviderEventDecision.objects.create(
            event=locked, outcome=ProviderEventDecision.Outcome.LINKED,
            payment=payment, decided_by=by,
        )  # fmt: skip
        details = {"event": locked.pk, "charge": charge.pk, "payment": payment.pk, "method": method}
        audit.record(EVENT_LINKED, actor=by, target=decision, reason=reason, details=details)
    return decision


def discard_event(event, *, reason: str, by) -> ProviderEventDecision:
    """«Tanca-la» (P-378 B): surt de la llista amb la nota al registre i passa a «Tancats». No
    mou cap diner."""
    reason = _note(reason)
    with transaction.atomic():
        locked = _lock_open(event, by)
        decision = ProviderEventDecision.objects.create(
            event=locked, outcome=ProviderEventDecision.Outcome.DISCARDED, decided_by=by
        )
        details = {"event": locked.pk}
        audit.record(EVENT_DISCARDED, actor=by, target=decision, reason=reason, details=details)
    return decision
