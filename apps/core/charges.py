"""Càrrec, pagament i departament: estructura bàsica (spec 00, HU-15 i HU-16, RN-60 a RN-76;
decisió 027). La 04 i el 05b hi construeixen al damunt sense canviar aquestes regles.

- L'estat d'un càrrec només canvia aquí, amb les transicions de RN-67, i cada canvi queda al
  registre d'activitat dins la mateixa transacció.
- «Pagat» només arriba des del proveïdor (notificació verificada, 05b), d'una conciliació
  confirmada pel tresorer (04) o d'un registre manual amb motiu (`record_manual_payment`, P-12 i
  RN-72; 072, Q-037). Cap vista del navegador no crida `mark_paid` (RN-71, CA-15.7).
- Transicions que hi afegeixen altres tasques: «retornat → pendent» (048, T-M05b-01), que
  només fa `reopen_returned`, i «pagat → pendent» (045, T-M04-12), que només fan
  `revert_paid_transfer` i, per a un pagament a mà (ENC-017; P-333 A), `revert_manual_payment`.
"""

from datetime import datetime, time
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.formats import number_format
from django.utils.translation import gettext as _

from . import audit, events
from .models import (
    AuditEntry,
    Charge,
    Department,
    Payment,
    PaymentCancellation,
    PrivateFile,
    validate_cents,
)
from .permissions import has_perm

S = Charge.Status

# RN-67. La resta de transicions es rebutgen (CA-15.4).
TRANSITIONS = {
    (S.PENDING, S.PAID),
    (S.PENDING, S.CANCELLED),
    (S.PAID, S.RETURNED),
    (S.PAID, S.CANCELLED),  # devolució total
}

# 045: «pagat → pendent», fora de TRANSITIONS perquè només la fan `revert_paid_transfer` i
# `revert_manual_payment` (ENC-017; P-333 A).
REVERT_TRANSFER = (S.PAID, S.PENDING)
# 048 (RN-M05b-14): «retornat → pendent», fora de TRANSITIONS perquè només la fa `reopen_returned`.
REOPEN_RETURNED = (S.RETURNED, S.PENDING)

# T-M05b-30: també la decisió del tresorer en tancar un intent «a revisar» amb «Pagat».
PAID_ORIGINS = {"provider", "reconciliation", "treasurer_decision"}

RECONCILE = "treasury.reconcile"  # T4 (M04-4): conciliar i desfer una conciliació
RETURNS = "payments.returns"  # B4 (M05b-4): registrar retornats i decidir el reintent
MANUAL_PAYMENT = "core.charges.record_manual"  # M14: registrar un cobrament manual (P-12)
PAYMENT_CANCELLED = "charges.payment_cancelled"

# S-M04-06: el centre de cost de les quotes, dins «General» (dades inicials de la T-M04-02).
FEES_COST_CENTRE = "Quotes de socis"


def euros(cents: int) -> str:
    """Un import en cèntims, per mostrar-lo: «120,00 €» en la llengua activa."""
    return f"{number_format(Decimal(cents) / 100, decimal_pos=2)} €"


def _ensure_can_manage_departments(by) -> None:
    if not has_perm(by, "core.departments.manage"):  # M7
        raise Http404


@transaction.atomic
def create_department(name: str, *, by) -> Department:
    _ensure_can_manage_departments(by)
    department = Department(name=name.strip())
    department.full_clean()
    department.save()
    audit.record("departments.created", actor=by, target=department, new=department.name)
    return department


@transaction.atomic
def rename_department(department: Department, name: str, *, by) -> Department:
    """P-410 (T-M04-22): amb registre (valor anterior). «General» és una entrada del sistema que
    el codi busca pel nom: no es reanomena (P-411)."""
    _ensure_can_manage_departments(by)
    if department.name == Department.GENERAL:
        raise ValidationError(_("El departament «General» és del sistema: no es reanomena."))
    old, department.name = department.name, name.strip()
    if department.name == old:
        return department
    department.full_clean()
    department.save(update_fields=["name"])
    audit.record(
        "departments.renamed", actor=by, target=department, field="name", old=old,
        new=department.name,
    )  # fmt: skip
    return department


@transaction.atomic
def deactivate_department(department: Department, *, by) -> None:
    """RN-75: un departament no s'esborra, es desactiva (CA-16.2)."""
    _ensure_can_manage_departments(by)
    if department.name == Department.GENERAL:
        # Hi van les quotes (CA-15.8): sense ell no se'n podria crear cap.
        raise ValidationError(_("El departament «General» no es pot desactivar."))
    if not department.active:
        return
    audit.record(
        "departments.deactivated", actor=by, target=department, field="active", old=True, new=False
    )
    department.active = False
    department.save(update_fields=["active"])


@transaction.atomic
def create_charge(
    person,
    *,
    kind: str,
    amount_cents: int,
    concept: str,
    origin: str,
    by,
    department=None,
    cost_centre=None,
) -> Charge:
    """Crea un càrrec pendent. Les quotes van sempre a «General / Quotes de socis» (CA-15.8,
    Q-18, S-M04-06). La resta porta el centre de cost que es triï, del seu departament, o cap."""
    # Abans de `full_clean`, que convertiria 12.5 en 12 sense dir res.
    validate_cents(amount_cents)
    if kind == Charge.Kind.FEE:
        general = Department.objects.get(name=Department.GENERAL)
        if department is not None and department != general:
            raise ValidationError(_("Les quotes van al departament «General»."))
        department = general
        fees = general.cost_centres.get(name=FEES_COST_CENTRE)
        if cost_centre is not None and cost_centre != fees:
            raise ValidationError(_("Les quotes van al centre de cost «Quotes de socis»."))
        cost_centre = fees
    if department is None:
        raise ValidationError(_("Tot càrrec necessita un departament."))
    charge = Charge(
        person=person,
        kind=kind,
        amount_cents=amount_cents,
        concept=concept.strip(),
        origin=origin,
        department=department,
        cost_centre=cost_centre,
    )
    charge.full_clean()
    charge.save()
    audit.record(
        "charges.created",
        actor=by,
        target=charge,
        details={
            "kind": kind,
            "amount_cents": amount_cents,
            "department": department.name,
            "cost_centre": cost_centre.name if cost_centre else None,
            "origin": origin,
        },
    )
    return charge


def _transition(
    charge: Charge, new_status: str, *, by, reason: str = "", details=None, allowed=TRANSITIONS
) -> Charge:
    locked = Charge.objects.select_for_update().get(pk=charge.pk)
    if (locked.status, new_status) not in allowed:
        raise ValidationError(
            _("Un càrrec «%(current)s» no pot passar a «%(new)s».")
            % {"current": locked.get_status_display(), "new": Charge.Status(new_status).label}
        )
    audit.record(
        "charges.status_changed",
        actor=by,
        target=locked,
        field="status",
        old=locked.status,
        new=new_status,
        reason=reason,
        details=details,
    )
    locked.status = new_status
    if new_status == S.CANCELLED:
        locked.cancel_reason = reason.strip()
        locked.cancel_category = (details or {}).get("category", "")
    locked.save(update_fields=["status", "cancel_reason", "cancel_category", "updated_at"])
    charge.refresh_from_db()
    return charge


@transaction.atomic
def mark_paid(charge: Charge, payment, *, origin: str, by) -> Charge:
    """Pendent → pagat. `origin`: «provider» (notificació verificada) o «reconciliation»
    (conciliació confirmada). `by` és qui ho confirma: el sistema o el tresorer."""
    _check_paid_origin(origin)
    return _paid(charge, payment, origin=origin, by=by)


def _check_paid_origin(origin: str) -> None:
    if origin == "manual":
        raise ValidationError(
            _("Un pagament a mà només es registra amb motiu des de la seva acció.")
        )
    if origin not in PAID_ORIGINS:
        raise ValidationError(
            _("Un càrrec només passa a pagat des del proveïdor o la conciliació.")
        )


def _paid(charge: Charge, payment: Payment, *, origin: str, by, reason: str = "") -> Charge:
    if payment.charge_id != charge.pk:
        raise ValidationError(_("El pagament no és d'aquest càrrec."))
    details = {"origin": origin, "payment": payment.pk}
    _transition(charge, S.PAID, by=by, reason=reason, details=details)
    # 049: a la mateixa transacció, per qualsevol camí (proveïdor, transferència o remesa). El 02
    # hi afegirà l'activitat quan el càrrec en tingui.
    events.emit(
        events.CHARGE_PAID,
        {
            "charge": charge.pk,
            "kind": charge.kind,
            "origin": charge.origin,
            "amount_cents": charge.amount_cents,
        },
    )
    return charge


@transaction.atomic
def record_payment(
    charge: Charge,
    *,
    method: str,
    origin: str,
    by,
    provider_status: str = "",
    provider_reference: str = "",
    transfer_reference: str = "",
    paid_at=None,
    reason: str = "",
) -> Payment:
    """Pagament confirmat (P-84): crea el pagament amb l'import del càrrec (RN-M05b-02) i passa
    el càrrec a pagat, tot o res. Les altres apps creen el pagament només per aquí. `origin`:
    «provider», «reconciliation» o «treasurer_decision» (T-M05b-30: el tresorer tanca un intent
    «a revisar» amb «Pagat»; llavors `by` és el tresorer i `reason`, el motiu), com a
    `mark_paid`; queda al pagament. `paid_at`: per defecte, ara; la conciliació hi passa el dia de
    valor de la línia de l'extracte (P-111, decisió 095)."""
    _check_paid_origin(origin)  # abans de crear res: la base de dades també el rebutjaria
    decided = origin == Payment.Origin.TREASURER_DECISION
    if decided and not reason.strip():
        raise ValidationError(_("La decisió del tresorer diu qui la pren i per què."))
    locked = Charge.objects.select_for_update().get(pk=charge.pk)
    payment = Payment.objects.create(
        charge=locked,
        method=method,
        origin=origin,
        amount_cents=locked.amount_cents,
        provider_status=provider_status,
        provider_reference=provider_reference,
        transfer_reference=transfer_reference,
        paid_at=paid_at or timezone.now(),
        recorded_by=by if decided else None,
        reason=reason.strip() if decided else "",
    )
    mark_paid(locked, payment, origin=origin, by=by)
    return payment


_MANUAL_PAYMENT_GUARDS = []


def register_manual_payment_guard(guard):
    """Els mòduls hi registren una comprovació del càrrec (bloquejat) abans d'un pagament que
    registra una persona; `guard(charge, by=by, **context)` llança un `ValidationError` per
    rebutjar-lo. El 05b hi posa els intents en curs o pagats
    (`payments.attempts.clear_manual_payment`; `context`: `deciding`, l'intent «a revisar» que el
    tresorer dona per pagat)."""
    if guard not in _MANUAL_PAYMENT_GUARDS:
        _MANUAL_PAYMENT_GUARDS.append(guard)
    return guard


def check_manual_payment(locked: Charge, by, **context) -> None:
    """Les comprovacions comunes d'un pagament que registra una persona: el pagament a mà (P-12)
    i la decisió «Pagat» d'un intent «a revisar» (05b). El càrrec, bloquejat; `context`, per a
    les guardes registrades."""
    if locked.person_id == by.person_id:
        raise ValidationError(_("Ningú no pot registrar el pagament d'un càrrec seu."))
    if locked.status != S.PENDING:
        raise ValidationError(_("Només es registra a mà el pagament d'un càrrec pendent."))
    for guard in _MANUAL_PAYMENT_GUARDS:
        guard(locked, by=by, **context)


def can_record_manual_payment(account, charge: Charge, *, permissions=None) -> bool:
    """P-1112 (126): surt l'enllaç «Registra un pagament a mà»? M14 amb el càrrec, pendent i no
    propi, com `record_manual_payment`. Només ajuda a no ensenyar un enllaç que respondria «no
    trobat»: la ruta i el servei ho tornen a comprovar (la ruta d'una quota demana també P10)."""
    return (
        charge.status == S.PENDING
        and charge.person_id != account.person_id
        and has_perm(account, MANUAL_PAYMENT, charge, write=True, permissions=permissions)
    )


@transaction.atomic
def record_manual_payment(charge: Charge, *, reason: str, by, paid_on=None, proof=None) -> Payment:
    """P-12 (RN-72; 072, Q-037 i Q-038): pendent → pagat per un pagament en efectiu o presencial
    que es registra a mà. Import sencer del càrrec, mètode «manual», motiu obligatori i qui ho fa,
    al pagament i al registre; tot o res. Només amb M14; sense, «no trobat». Ningú no registra el
    pagament d'un càrrec seu, ni amb una guarda registrada en contra (un altre intent en curs).
    `paid_on`: la data de cobrament, avui per defecte i mai futura. `proof`: el comprovant
    opcional, un fitxer pujat (P-12b, Q-038), que es comprova pel contingut i queda privat. L'ingrés
    a la tresoreria i el soci són de qui crida (`treasury.services.record_manual_payment`)."""
    if charge is None or not has_perm(by, MANUAL_PAYMENT, charge, write=True):
        raise Http404
    if not reason.strip():
        raise ValidationError(_("Per registrar un pagament a mà cal un motiu."))
    locked = Charge.objects.select_for_update().get(pk=charge.pk)
    check_manual_payment(locked, by)
    today = timezone.localdate()
    paid_on = paid_on or today
    if paid_on > today:
        raise ValidationError(_("La data de cobrament no pot ser futura."))
    proof_file = proof and _store_proof(proof, locked.person)
    payment = Payment.objects.create(
        charge=locked,
        method=Payment.Method.MANUAL,
        origin=Payment.Origin.MANUAL,
        amount_cents=locked.amount_cents,
        paid_at=(
            timezone.now()
            if paid_on == today
            else timezone.make_aware(datetime.combine(paid_on, time.min))
        ),
        recorded_by=by,
        reason=reason.strip(),
        proof=proof_file,
    )
    _paid(locked, payment, origin="manual", by=by, reason=payment.reason)
    return payment


_UNPAYABLE_CHECKS = []


def register_unpayable_check(check):
    """P-1258 (A; decisió 132): **l'únic lloc** on un mòdul declara que un càrrec encara «pendent»
    ja no s'ha de pagar, perquè el que pagava s'ha cancel·lat. `check(charge_ids)` rep els
    identificadors (una llista o una consulta) i torna els que ja no es paguen."""
    if check not in _UNPAYABLE_CHECKS:
        _UNPAYABLE_CHECKS.append(check)
    return check


def unpayable(charge_ids) -> set[int]:
    """Dels càrrecs `charge_ids`, els que ja no pot pagar ningú: ni el soci, ni el convidat, ni cap
    cobrament automàtic. El tresorer encara hi pot casar una transferència o anul·lar-los."""
    return {pk for check in _UNPAYABLE_CHECKS for pk in check(charge_ids)}


class CancelNotAllowed(ValidationError):
    """El càrrec no es pot anul·lar ara: una guarda registrada no ho deixa (RN-M05b-22) o s'acaba
    de pagar (ENC-092)."""


_CANCEL_GUARDS = []


def register_cancel_guard(guard):
    """Com `register_manual_payment_guard`, abans d'anul·lar un càrrec: `guard(charge)`, amb el
    càrrec bloquejat, llança `CancelNotAllowed`. El 05b hi posa els que són en una remesa
    (`payments.attempts.ensure_cancel_allowed`)."""
    if guard not in _CANCEL_GUARDS:
        _CANCEL_GUARDS.append(guard)
    return guard


@transaction.atomic
def cancel(charge: Charge, reason: str, *, by, category: str = "") -> Charge:
    """Pendent o pagat (devolució total) → anul·lat, amb motiu (CA-15.5). `category`: buida o
    «exemption» (RN-M01-72); queda al càrrec i al registre. `CancelNotAllowed` si una guarda
    registrada no ho deixa, o si qui el crida el tenia per pendent i mentrestant s'ha pagat: un
    càrrec pagat només s'anul·la amb la devolució."""
    if not reason.strip():
        raise ValidationError(_("Per anul·lar un càrrec cal un motiu."))
    if category and category not in Charge.CancelCategory.values:
        raise ValidationError(_("Categoria d'anul·lació desconeguda."))
    details = {"category": category} if category else None
    locked = Charge.objects.select_for_update().get(pk=charge.pk)
    if charge.status == S.PENDING and locked.status == S.PAID:
        raise CancelNotAllowed(_("Aquest càrrec s'acaba de pagar. Torna a carregar la pàgina."))
    for guard in _CANCEL_GUARDS:
        guard(locked)
    return _transition(charge, S.CANCELLED, by=by, reason=reason, details=details)


AMOUNT_CHANGED = "charges.amount_changed"


@transaction.atomic
def change_amount(charge: Charge, amount_cents: int, *, by, reason: str) -> Charge:
    """Import d'un càrrec pendent i sense cap pagament (072, tercera instrucció, punt 2: els
    terminis). Qui el crida comprova el permís i que no hi hagi cap intent de cobrament en curs.
    Queda al registre amb el valor anterior i el motiu."""
    if not reason.strip():
        raise ValidationError(_("Per canviar l'import d'un càrrec cal un motiu."))
    validate_cents(amount_cents)
    locked = Charge.objects.select_for_update().get(pk=charge.pk)
    if locked.status != S.PENDING or locked.payments.exists():
        raise ValidationError(
            _("Només es pot canviar l'import d'un càrrec pendent i sense cap pagament.")
        )
    if locked.amount_cents != amount_cents:
        audit.record_changes(
            AMOUNT_CHANGED,
            actor=by,
            target=locked,
            changes={"amount_cents": (locked.amount_cents, amount_cents)},
            reason=reason,
        )
        locked.amount_cents = amount_cents
        locked.save(update_fields=["amount_cents", "updated_at"])
    return locked


def payers_since(kinds, since) -> set[int]:
    """Ids de les persones amb un càrrec pagat d'algun d'aquests tipus i un pagament que compta
    (sense anul·lació, 045) des de `since` (T-M07-42: l'excepció de client del 07)."""
    return set(
        Payment.objects.filter(
            charge__kind__in=kinds, charge__status=S.PAID, paid_at__gte=since,
            cancellation__isnull=True,
        ).values_list("charge__person_id", flat=True)
    )  # fmt: skip


def active_payments(charge: Charge) -> list[Payment]:
    """Els pagaments del càrrec que compten: els que no tenen anul·lació (045). Amb la
    precàrrega `payments__cancellation` no fa cap consulta."""
    return [payment for payment in charge.payments.all() if not hasattr(payment, "cancellation")]


@transaction.atomic
def revert_paid_transfer(charge: Charge, reason: str, *, by) -> PaymentCancellation:
    """045 (CA-T10.5, CA-T10.6): «pagat → pendent» d'un càrrec que una transferència conciliada
    va posar en «pagat» per error. El pagament queda anul·lat amb el mateix motiu, tot o res i al
    registre. Només amb T4 (el tresorer); sense, «no trobat». Targeta, Bizum i domiciliació es
    corregeixen amb una devolució. No toca el soci ni el carnet (P-110), ni la tresoreria: el
    contramoviment i la línia de l'extracte són de qui crida (la conciliació de la 04)."""
    if not has_perm(by, RECONCILE, write=True):
        raise Http404
    if not reason.strip():
        raise ValidationError(_("Per tornar un càrrec a pendent cal un motiu."))
    locked = Charge.objects.select_for_update().get(pk=charge.pk)
    if locked.status != S.PAID:
        raise ValidationError(_("Només es pot tornar a pendent un càrrec pagat."))
    payments = active_payments(locked)
    # Una transferència només arriba a «pagat» per la conciliació (RN-T18; `mark_paid`).
    if len(payments) != 1 or payments[0].method != Payment.Method.TRANSFER:
        raise ValidationError(
            _("Només una transferència conciliada torna a pendent; la resta, amb una devolució.")
        )
    cancellation = _cancel_payment(payments[0], reason, by=by, origin="045")
    _transition(
        charge,
        S.PENDING,
        by=by,
        reason=reason,
        details={"origin": "045", "payment": payments[0].pk},
        allowed={REVERT_TRANSFER},
    )
    return cancellation


@transaction.atomic
def revert_manual_payment(payment: Payment, reason: str, *, by) -> Charge:
    """ENC-017 (P-333 A, darrere de l'interruptor del 05b): «pagat → pendent» d'un càrrec que un
    pagament a mà (P-12) va pagar per error, com la 045. El pagament no es toca: queda anul·lat
    amb el motiu, tot o res i al registre (amb l'estat anterior). Només amb M14 amb el càrrec,
    com el registre; sense, «no trobat». Ningú no corregeix un càrrec seu. Un pagament ja anul·lat
    o que no és a mà es rebutja: tornar a enviar el formulari no fa res més. El contramoviment de
    l'ingrés, el rebut i la quota són de qui crida (`payments.manual_corrections`)."""
    if payment is None or not has_perm(by, MANUAL_PAYMENT, payment.charge, write=True):
        raise Http404
    if not reason.strip():
        raise ValidationError(_("Per anul·lar un pagament a mà cal un motiu."))
    locked = Charge.objects.select_for_update().get(pk=payment.charge_id)
    if locked.person_id == by.person_id:
        raise ValidationError(_("Ningú no pot corregir el pagament d'un càrrec seu."))
    if payment.method != Payment.Method.MANUAL:
        raise ValidationError(_("Només es corregeix així un pagament registrat a mà."))
    if PaymentCancellation.objects.filter(payment=payment).exists():
        raise ValidationError(_("Aquest pagament ja està anul·lat."))
    if locked.status != S.PAID:
        raise ValidationError(_("Només es corregeix el pagament a mà d'un càrrec pagat."))
    _cancel_payment(payment, reason, by=by, origin="P-333")
    return _transition(
        locked,
        S.PENDING,
        by=by,
        reason=reason,
        details={"origin": "P-333", "payment": payment.pk},
        allowed={REVERT_TRANSFER},
    )


def _cancel_payment(payment: Payment, reason: str, *, by, origin: str) -> PaymentCancellation:
    """El pagament no es toca: una fila nova diu que ja no compta, amb el motiu i qui."""
    cancellation = PaymentCancellation.objects.create(
        payment=payment, reason=reason.strip(), cancelled_by=by
    )
    audit.record(
        PAYMENT_CANCELLED,
        actor=by,
        target=payment,
        reason=reason,
        details={"charge": payment.charge_id, "origin": origin},
    )
    return cancellation


def _can_handle_returns(by) -> bool:
    return has_perm(by, RETURNS, write=True)


@transaction.atomic
def mark_returned(charge: Charge, reason: str, *, by) -> PaymentCancellation:
    """RN-67 (CA-M05b-18): «pagat → retornat» quan el banc retorna un rebut domiciliat. `reason`:
    el codi i el motiu del banc. El pagament queda anul·lat amb el mateix motiu (P-240, opció per
    defecte): ja no compta per a la validesa del soci (RN-M05b-18) i, si el càrrec es reobre i es
    torna a pagar, només compta el pagament nou. Tot o res i al registre. Només el tresorer (B4);
    sense, «no trobat». Ni la sortida i la comissió del retorn (04) ni l'avís al soci
    (`members.on_fee_returned`) són d'aquí: els fa el flux de retornats del 05b (T-M05b-12)."""
    if not _can_handle_returns(by):
        raise Http404
    if not reason.strip():
        raise ValidationError(_("Per marcar un càrrec com a retornat cal un motiu."))
    locked = Charge.objects.select_for_update().get(pk=charge.pk)
    if locked.status != S.PAID:
        raise ValidationError(_("Només es pot marcar com a retornat un càrrec pagat."))
    payments = active_payments(locked)
    # Els retornats són de rebuts domiciliats (M05b-6, DirectDebitItem); la resta, devolució.
    if len(payments) != 1 or payments[0].method != Payment.Method.DIRECT_DEBIT:
        raise ValidationError(
            _("Només es retorna un rebut domiciliat; la resta es corregeix amb una devolució.")
        )
    cancellation = _cancel_payment(payments[0], reason, by=by, origin="RN-M05b-14")
    _transition(charge, S.RETURNED, by=by, reason=reason, details={"payment": payments[0].pk})
    return cancellation


@transaction.atomic
def reopen_returned(charge: Charge, reason: str, *, by) -> Charge:
    """048 (RN-M05b-14; CA-M05b-18): «retornat → pendent» quan el tresorer confirma un reintent a
    una remesa posterior o envia l'alternativa de pagament. Motiu obligatori i al registre. El
    retorn i la seva comissió ja són a la tresoreria i no es toquen; el pagament nou entra per
    `record_payment`, amb el seu ingrés. Només el tresorer (B4) o el procés que aplica el reintent
    que ell ha confirmat (un actor «sistema»); la resta, «no trobat». Quants intents i què es fa
    segons el codi del retorn (RN-M05b-15) és del 05b."""
    system = isinstance(by, audit.Actor) and by.kind == AuditEntry.ActorKind.SYSTEM
    if not (system or _can_handle_returns(by)):
        raise Http404
    if not reason.strip():
        raise ValidationError(_("Per tornar a pendent un càrrec retornat cal un motiu."))
    return _transition(
        charge,
        S.PENDING,
        by=by,
        reason=reason,
        details={"origin": "048"},
        allowed={REOPEN_RETURNED},
    )


def _store_proof(uploaded, person):
    """P-12b: el comprovant, privat i a nom de la persona del càrrec. Si després es desfà la
    transacció (p. ex. un compte d'ingrés no vàlid), el fitxer queda sense fila i l'esborra la
    tasca diària (`files.purge_orphan_files`; P-12c)."""
    from . import files

    content_type = files.validate_upload(uploaded)
    extension = {
        "application/pdf": "pdf",
        "image/png": "png",
        "image/webp": "webp",
        "image/heic": "heic",
    }
    return files.store(
        uploaded.read(),
        owner=person,
        kind=PrivateFile.Kind.PAYMENT_PROOF,
        content_type=content_type,
        download_name=f"comprovant-pagament.{extension.get(content_type, 'jpg')}",
    )
