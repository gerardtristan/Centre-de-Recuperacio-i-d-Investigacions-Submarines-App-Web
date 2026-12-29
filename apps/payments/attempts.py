"""Intents de pagament: crear-los i canviar-ne l'estat (T-M05b-03; RN-M05b-02, 03 i 04).

S'obren intents amb targeta i amb Bizum, els dos mètodes que passen pel proveïdor (T-M05b-04), i
amb transferència (T-M05b-06). La domiciliació s'hi afegeix a la seva tasca; cap línia d'aquí toca
el mandat."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import audit, business_settings, charges
from apps.core.models import Charge
from apps.core.permissions import has_perm

from .models import PaymentAttempt

# Els que tria el soci a la pantalla de pagament; la targeta guardada l'obre el sistema
# (`checkout.charge_saved_card`, T-M05b-15), i el manual, el rebut d'un pagament registrat a mà
# (`transfers.on_payment_saved`, P-12).
SCREEN_METHODS = frozenset(
    {PaymentAttempt.Method.CARD, PaymentAttempt.Method.BIZUM, PaymentAttempt.Method.TRANSFER}
)
ENABLED_METHODS = SCREEN_METHODS | {PaymentAttempt.Method.SAVED_CARD, PaymentAttempt.Method.MANUAL}

_S = PaymentAttempt.Status
# En curs: encara pot acabar cobrat i el càrrec no admet cap altre intent ni cap remesa.
IN_FLIGHT = (_S.IN_PROGRESS, _S.SENT_TO_BANK)
# A més dels en curs, els «a revisar» (una targeta o un Bizum sense resposta clara): potser ja
# s'han cobrat. Cap pagament a mà no hi conviu (P-12).
MAY_BE_CHARGED = (*IN_FLIGHT, _S.TO_REVIEW)
# Per què cap cobrament automàtic no toca un càrrec (`uncollectable`).
IN_PROGRESS = gettext_lazy("Té un pagament en curs o en una altra remesa")
UNDER_REVIEW = gettext_lazy("Té un pagament per revisar")
TRANSFER_PROPOSED = gettext_lazy("Té una transferència per confirmar")
NO_LONGER_DUE = gettext_lazy("Ja no s'ha de pagar: allò que pagava s'ha cancel·lat")
MANUAL_IN_FLIGHT = gettext_lazy(
    "Aquest càrrec té un pagament en curs o per revisar (targeta, Bizum o domiciliació): no es "
    "pot registrar a mà fins que es resolgui, per no cobrar-lo dues vegades."
)
TRANSFER_IN_STATEMENT = gettext_lazy(
    "El banc ja porta una transferència d'aquest càrrec, o una que ho podria ser. Decideix-la "
    "abans a «Conciliació»: si és d'aquest càrrec, confirma-la o casa-la, i aquest pagament sobra "
    "i s'ha de tornar; si no, exclou-la amb «Exclou la línia»."
)
MANUAL_ALREADY_PAID = gettext_lazy(
    "Aquest càrrec ja té un pagament confirmat: no se'n pot registrar un altre a mà."
)


class MethodNotAllowed(Exception):
    """Mètode desconegut o que encara no es pot fer servir."""


class ChargeNotPayable(Exception):
    """El càrrec no és «pendent»: no s'hi obre cap intent."""


class AttemptInProgress(Exception):
    """RN-M05b-04: el càrrec ja té un intent en curs; el nou espera que acabi o caduqui."""


class PaymentUnderReview(AttemptInProgress):
    """P-1249 (A; decisió 132): el càrrec té un pagament «a revisar», que potser ja s'ha cobrat."""


class AttemptAlreadyPaid(Exception):
    """RN-M05b-04: el càrrec ja té un intent pagat."""


# VC-17: minuts que la pantalla espera un Bizum. Només de la pantalla: la caducitat de l'ordre
# la fixa el proveïdor (P-45 punt 13).
BIZUM_UI_TIMEOUT = "payments.bizum_ui_timeout_minutes"

# Els dos índexs únics parcials de RN-M05b-04, amb l'error que en surt.
_CONFLICTS = {
    "payment_attempt_one_in_progress": AttemptInProgress,
    "payment_attempt_one_paid": AttemptAlreadyPaid,
}


@transaction.atomic
def update_review(attempt: PaymentAttempt, *, reason: str, code: str, by) -> PaymentAttempt:
    """Un intent que ja és «a revisar» rep un fet nou del proveïdor: el motiu i el codi canvien
    (l'estat no) i queda al registre amb el valor anterior."""
    locked = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
    if locked.status != PaymentAttempt.Status.TO_REVIEW:
        raise ValidationError(_("Només es canvia el motiu d'un intent «a revisar»."))
    old = locked.review_reason
    if (old, locked.review_code) == (reason.strip(), code):
        return locked  # res de nou (una notificació repetida): ni registre ni avís
    locked.review_reason, locked.review_code = reason.strip(), code
    locked.save(update_fields=["review_reason", "review_code", "updated_at"])
    audit.record(
        "payments.attempt_review_updated",
        actor=by,
        target=locked,
        field="review_reason",
        old=old,
        new=locked.review_reason,
        details={"code": code},
    )
    return locked


def of_person(person, *, viewer, perms=None):
    """Els intents dels càrrecs d'una persona per a la fitxa del soci (ENC-123, P-1275 B), el més
    recent primer, o `None` si `viewer` no pot veure els pagaments (B6)."""
    if not has_perm(viewer, "payments.view", permissions=perms):
        return None
    attempts = PaymentAttempt.objects.filter(charge__person=person).select_related("charge")
    return attempts.order_by("-created_at", "-pk")


def uncollectable(charge_ids) -> dict:
    """{càrrec: motiu} dels que cap cobrament automàtic no ha de tocar, perquè potser ja s'han
    pagat: amb un intent que encara els pot cobrar o «a revisar» (P-392, RN-M05b-31), o amb una
    transferència que l'extracte proposa i ningú no ha confirmat. La regla única de la remesa, la
    targeta guardada i el seu avís previ. Llegeix les propostes desades: qui la crida les posa al
    dia abans de bloquejar cap càrrec (`reconciliation.refresh`). Des de la pantalla, un «a
    revisar» també atura el soci (`checkout`, P-1249). Ni els que ja no s'han de pagar (P-1258)."""
    from apps.treasury import reconciliation  # la 04 importa el 05b

    found = PaymentAttempt.objects.filter(charge__in=charge_ids, status__in=MAY_BE_CHARGED)
    states = list(found.values_list("charge_id", "status"))
    return {
        **dict.fromkeys(charges.unpayable(charge_ids), NO_LONGER_DUE),
        **{charge: IN_PROGRESS for charge, status in states if status in IN_FLIGHT},
        **{charge: UNDER_REVIEW for charge, status in states if status == _S.TO_REVIEW},
        **dict.fromkeys(reconciliation.proposed_charges(charge_ids), TRANSFER_PROPOSED),
    }


def others_may_collect(attempt: PaymentAttempt) -> bool:
    """Un altre intent del mateix càrrec encara pot cobrar-lo (en curs, al banc o «a revisar"):
    pagar aquest seria cobrar dues vegades (097; la mateixa regla que el pagament a mà)."""
    others = PaymentAttempt.objects.filter(charge_id=attempt.charge_id, status__in=MAY_BE_CHARGED)
    return others.exclude(pk=attempt.pk).exists()


def waiting_transfers(charge: Charge):
    """Les transferències anunciades que l'extracte encara no ha portat."""
    method = PaymentAttempt.Method.TRANSFER
    return PaymentAttempt.objects.filter(charge=charge, status=_S.IN_PROGRESS, method=method)


def abandon_waiting_transfer(charge: Charge, by) -> None:
    """P-136 (opció per defecte): una transferència que s'espera no té cap ordre al proveïdor, i
    la plataforma la pot deixar sola: triar targeta o Bizum la marca «abandonada» (RN-M05b-04), i
    `clear_manual_payment`, també. Si la transferència arriba igualment, la
    conciliació la veu d'un càrrec ja pagat i la deixa a revisar per tornar-la (LT6)."""
    for attempt in waiting_transfers(charge):
        transition(attempt, _S.ABANDONED, by=by, reason="Pagat amb un altre mètode")


@transaction.atomic
def clear_manual_payment(charge: Charge, *, by, deciding=None) -> None:
    """Guarda del pagament a mà (P-12), que la 00 crida abans de crear-lo, amb el càrrec bloquejat
    (`charges.register_manual_payment_guard`). Mai si l'extracte porta una línia per decidir
    d'aquest càrrec, l'hagin anunciat o no (MAN-76). Una transferència només anunciada queda
    abandonada si l'extracte tampoc no en porta cap que ho pugui ser (P-1266 A, decisió 133); la
    resta d'intents, com `ensure_manual_payment_allowed`. Qui la crida posa l'extracte al dia abans
    de bloquejar el càrrec (`reconciliation.refresh`)."""
    from apps.treasury import reconciliation  # la 04 importa el 05b

    waiting = waiting_transfers(charge)
    ensure_manual_payment_allowed(charge, deciding=deciding, ignoring=waiting)
    announced = waiting.exists()
    arrived = reconciliation.may_have_arrived if announced else reconciliation.names_the_charge
    if arrived(charge):
        raise ValidationError(TRANSFER_IN_STATEMENT)
    if announced:
        abandon_waiting_transfer(charge, by)


@transaction.atomic
def ensure_manual_payment_allowed(charge: Charge, *, deciding=None, ignoring=None) -> None:
    """Cap intent que potser ja hagi cobrat el càrrec ni cap intent pagat. `deciding`: l'intent «a
    revisar» que el tresorer dona per pagat (`reviews.close`), que no compta contra si mateix;
    `ignoring`: els intents que decideix qui la crida. No canvia res: també la fan servir els
    terminis de la quota (01)."""
    states = PaymentAttempt.objects.filter(charge=charge)
    if deciding is not None:
        states = states.exclude(pk=deciding.pk)
    if ignoring is not None:
        states = states.exclude(pk__in=ignoring)
    states = states.values_list("status", flat=True)
    if any(status in MAY_BE_CHARGED for status in states):
        raise ValidationError(MANUAL_IN_FLIGHT)
    if _S.PAID in states:
        raise ValidationError(MANUAL_ALREADY_PAID)


def ensure_cancel_allowed(charge: Charge) -> None:
    """RN-M05b-22 i L-M05b-07: guarda d'anul·lar un càrrec (`charges.register_cancel_guard`). El
    que ja és en una remesa el cobrarà el banc, i la remesa es casa sencera: amb un càrrec
    anul·lat no es podria casar mai. Una targeta o un Bizum en curs no l'aturen: si acaben
    cobrats, el pagament queda «a revisar» (`processing`)."""
    at_the_bank = PaymentAttempt.objects.filter(charge=charge, status=_S.SENT_TO_BANK)
    if charge.status == Charge.Status.PENDING and at_the_bank.exists():
        raise charges.CancelNotAllowed(
            _(
                "Aquest càrrec és en una remesa: no es pot anul·lar fins que el banc el cobri o "
                "s'anul·li la remesa."
            )
        )


def create_attempt(
    charge: Charge, method: str, *, started_by=None, guest_link=None, settled: bool = False
) -> PaymentAttempt:
    """Obre un intent «creat» per a un càrrec pendent, amb l'import del càrrec (RN-M05b-02): no
    hi ha manera de passar-ne un altre. `started_by`: el compte que paga, o res si és el sistema
    o un convidat; `guest_link`: l'enllaç amb què paga el convidat (T-M05b-08). `settled`: l'obre
    el sistema per a un càrrec que una transferència ja ha pagat (`transfers`, P-137)."""
    if method not in ENABLED_METHODS:
        raise MethodNotAllowed(method)
    charge = Charge.objects.get(pk=charge.pk)  # l'estat i l'import desats, no una còpia vella
    if charge.status != (Charge.Status.PAID if settled else Charge.Status.PENDING):
        raise ChargeNotPayable(charge.status)
    # RN-M05b-24: un Bizum en curs conserva el termini amb què ha començat.
    timeout = (
        business_settings.get(BIZUM_UI_TIMEOUT) if method == PaymentAttempt.Method.BIZUM else None
    )
    attempt = PaymentAttempt.objects.create(
        charge=charge,
        method=method,
        amount_cents=charge.amount_cents,
        started_by=started_by,
        guest_link=guest_link,
        ui_timeout_minutes=timeout,
    )
    details = {"charge": charge.pk, "method": method, "amount_cents": attempt.amount_cents}
    if settled or (started_by is None and guest_link is None):
        actor = audit.system("payments")
    else:
        actor = started_by or audit.guest(guest_link.person, guest_link.pk)
    audit.record("payments.attempt_created", actor=actor, target=attempt, details=details)
    return attempt


@transaction.atomic
def transition(
    attempt: PaymentAttempt, new_status: str, *, by, reason: str = "", code: str = ""
) -> PaymentAttempt:
    """Canvia l'estat segons RN-M05b-03 i ho deixa al registre d'activitat, dins la mateixa
    transacció. `by`: un compte o un actor del registre (`audit.system`, `audit.guest`).
    «A revisar» demana el motiu."""
    locked = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
    change = {"field": "status", "old": locked.status, "new": new_status, "reason": reason}
    locked.check_transition(locked.status, new_status)
    if locked.status == PaymentAttempt.Status.TO_REVIEW and not reason.strip():
        # 097: d'«a revisar» se'n surt amb la decisió del tresorer i el seu motiu.
        raise ValidationError(_("Per treure un intent d'«a revisar» cal el motiu del tresorer."))
    fields = ["status", "updated_at"]
    if new_status == PaymentAttempt.Status.TO_REVIEW:
        if not reason.strip():
            raise ValidationError(_("Per deixar un intent «a revisar» cal un motiu."))
        locked.review_reason, locked.review_code = reason.strip(), code
        fields += ["review_reason", "review_code"]
    locked.status = new_status
    try:
        with transaction.atomic():
            locked.save(update_fields=fields)
    except IntegrityError as error:
        name = getattr(getattr(error.__cause__, "diag", None), "constraint_name", None)
        if name not in _CONFLICTS:
            raise
        raise _CONFLICTS[name] from error
    audit.record("payments.attempt_status_changed", actor=by, target=locked, **change)
    if change["old"] in IN_FLIGHT and new_status not in IN_FLIGHT:
        from .transfers import issue_waiting_receipt  # `transfers` importa aquest mòdul

        issue_waiting_receipt(locked)
    return locked
