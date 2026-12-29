"""Conciliació de l'extracte, primera part: estats de les línies i propostes (T-M04-11; P-M04-E
pas 2; RN-T15, RN-T17b, RN-T18; CA-T09.1 a CA-T09.3). Aquí no es paga res: un càrrec només passa
a «pagat» quan el tresorer confirma la conciliació (RN-T16, RN-M05b-05; T-M04-12).

`refresh()` dona estat a cada línia que la conciliació pot casar (`imports.statement_lines`) i
torna a calcular les que encara són obertes (pendents o proposades), perquè els càrrecs canvien:
- **Proposada** (CA-T09.2): línia d'entrada amb referències vàlides de càrrecs pendents i la
  suma dels càrrecs igual a l'import (una referència, o diverses: LT5).
- **Pendent i a revisar** (CA-T09.3, LT3, LT4, LT6), sense proposta: referència vàlida amb un
  import diferent, d'un càrrec que ja no està pendent, que no és de cap càrrec o que ja és en la
  proposta d'una línia anterior; o sense referència i un sol càrrec pendent del mateix import.
- **Proposada amb una liquidació** (T-M04-13b; P-M04-F pas 2; CA-T11.1): línia d'entrada sense
  referències de càrrec amb l'import del net d'una sola liquidació «rebuda» del proveïdor, del
  dia de l'abonament als `SETTLEMENT_DAYS` dies següents (P-364). Només compten les línies
  obertes. Una liquidació amb l'identificador (4 caràcters o més) al concepte d'una sola línia
  és d'aquella línia; per a la resta, si encara n'hi ha més d'una, o la mateixa liquidació
  encaixa amb dues línies, «a revisar» sense proposta, i el tresorer tria entre les candidates
  (`settlement_choices`). Una parella (línia, liquidació) desfeta no es torna a proposar. Es
  confirma amb `settlements.confirm_line` i es desfà amb `undo`.
- **A revisar per «conciliació desfeta»** (P-113, 131): una línia que `undo` ha deixat així no es
  torna a calcular, i no té cap proposta fins que el tresorer la casa o l'exclou.
- **Pendent**: la resta (sortides, línies sense cap coincidència). Que tota línia sense
  referència vagi a revisar (LT2) és la P-101.
Cada canvi d'estat queda al registre d'activitat (RN-T13), sense el concepte de la línia.
Les línies d'un extracte desfet que eren obertes tornen a pendent, sense proposta.
El criden la importació en confirmar o desfer un extracte (senyal `bank_statement.changed`),
`confirm` i, abans de mostrar res, les pantalles de la T-M04-14 i la T-M04-15.

`confirm()` (T-M04-12; P-M04-E passos 3 i 4; CA-T10.1 a CA-T10.3): el tresorer confirma la
proposta d'una línia. Cada càrrec passa a «pagat» amb un pagament per transferència i el seu
ingrés al banc; si és una quota, s'avisa el 01. `undo()` la desfà (CA-T10.4 a CA-T10.6, 045).

`match()` (T-M04-12e; P-M04-E pas 3; LT2; RN-T17): el tresorer casa a mà una línia d'entrada
pendent amb un o més càrrecs pendents que en sumen l'import exacte, amb un motiu obligatori que
queda al registre (P-337, 131), i passa el mateix que en confirmar una proposta.
`pending_charges()` els busca per referència o número de soci. `match_movements()` (T-M04-12f;
CA-T07.2): una línia pendent, d'entrada o de sortida, amb un o més moviments del banc que ja hi
són (`matchable_movements`), sense moure cap diner; i, a mà, una liquidació rebuda amb el net
exacte (`settlement_choices`, P-395). Es desfan amb `undo` (P-394).

`exclude()` (T-M04-14; RN-T15, CA-T12.1, LT11): el tresorer exclou una línia pendent o proposada
(T-M04-14d, 097) amb motiu obligatori. No crea cap moviment ni toca cap càrrec; la proposta es
perd i la línia surt de la llista «a revisar». `undo_exclusion()` (T-M04-14d; 097, P-192) la torna
a pendent amb motiu, que queda al registre, i `refresh()` la torna a proposar si escau.
`to_review()` és aquesta llista (CA-T13.1): les línies obertes amb la marca i el motiu. Els
pagaments «a revisar» del 05b encara no hi són (P-191). Permisos: P-190.
"""

import re
from collections import Counter
from datetime import datetime, time, timedelta

from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.db.models import Count, Exists, Max, OuterRef, Q
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit
from apps.core.charges import active_payments, euros, record_payment, revert_paid_transfer
from apps.core.imports import statement_lines
from apps.core.models import Charge, Payment
from apps.core.permissions import has_perm
from apps.members import fees as member_fees
from apps.members import services as members
from apps.payments.models import PaymentAttempt

from . import services
from .models import (
    Movement,
    ProviderSettlement,
    Reconciliation,
    ReconciliationUndo,
    StatementLineState,
    TransferReference,
    TreasuryAccount,
)
from .references import prefixes, references_in, transfer_reference

STATE_CHANGED = "treasury.statement_line_state_changed"
CONFIRMED = "treasury.reconciliation_confirmed"
EXCLUDED = "treasury.statement_line_excluded"
EXCLUSION_UNDONE = "treasury.statement_line_exclusion_undone"  # T-M04-14d (097, P-192)
UNDONE = "treasury.reconciliation_undone"
VIEW = "treasury.view"  # T1, per veure la pantalla de conciliació
RECONCILE = "treasury.reconcile"  # T4, «Conciliar i desfer una conciliació» (M04-4)
EXCLUDE = "treasury.exclude"  # T8, «Excloure una línia de l'extracte» (P-190, 095)
REVIEW = "treasury.review"  # T10, la llista «a revisar»; «Sí» també tanca (P-190, P-390)
OPEN = (StatementLineState.Status.PENDING, StatementLineState.Status.PROPOSED)
Reason = StatementLineState.ReviewReason
AMBIGUOUS = Reason.SETTLEMENT_AMBIGUOUS
SETTLEMENT_DAYS = 5  # P-364: l'abonament arriba al banc com a molt 5 dies després de la liquidació
NAMED_MIN = 4  # un identificador més curt sortiria a qualsevol concepte


def _evaluate(line, found, charges_by_reference, single_charge_by_amount, taken):
    """(estat, motiu de la revisió, càrrecs proposats) d'una línia; `found`, les seves
    referències vàlides."""
    if line.amount_cents <= 0:
        return StatementLineState.Status.PENDING, "", []
    if not found:
        single = single_charge_by_amount.get(line.amount_cents)
        reason = Reason.AMOUNT_ONLY if single is not None and single not in taken else ""
        return StatementLineState.Status.PENDING, reason, []
    charges = [charges_by_reference.get(reference) for reference in found]
    if None in charges:
        reason = Reason.UNKNOWN_REFERENCE
    elif any(charge.status != Charge.Status.PENDING for charge in charges):
        reason = Reason.CHARGE_NOT_PENDING
    elif any(charge.pk in taken for charge in charges):
        reason = Reason.REPEATED_REFERENCE
    elif sum(charge.amount_cents for charge in charges) != line.amount_cents:
        reason = Reason.AMOUNT_MISMATCH
    else:
        taken.update(charge.pk for charge in charges)
        return StatementLineState.Status.PROPOSED, "", charges
    return StatementLineState.Status.PENDING, reason, []


def _snapshot(status, reason, charge_ids, settlement_id=None):
    snapshot = {
        "status": status,
        "to_review": bool(reason),
        "review_reason": reason,
        "charges": charge_ids,
    }
    if settlement_id:
        snapshot["settlement"] = settlement_id
    return snapshot


PLAIN = _snapshot(StatementLineState.Status.PENDING, "", [])


def _apply(
    state,
    status,
    reason,
    charges,
    *,
    created,
    actor=None,
    action=STATE_CHANGED,
    why="",
    settlement=None,
) -> None:
    """Desa l'estat si ha canviat i en deixa l'entrada al registre."""
    charge_ids = sorted(charge.pk for charge in charges)
    new = _snapshot(status, reason, charge_ids, settlement and settlement.pk)
    old = None
    if not created:
        old = _snapshot(
            state.status,
            state.review_reason,
            sorted(charge.pk for charge in state.proposed_charges.all()),
            state.proposed_settlement_id,
        )
        if old == new:
            return
    state.status, state.to_review, state.review_reason = status, bool(reason), reason
    state.proposed_settlement = settlement
    state.save()
    state.proposed_charges.set(charges)
    audit.record(
        action,
        actor=actor or audit.system("treasury.reconciliation"),
        target=state,
        old=old,
        new=new,
        reason=why,
        details={"line": state.statement_line_id},
    )


def unreconciled_count(account) -> int:
    """Cua de feina de l'Inici: les línies per conciliar (pendents o proposades) que la pantalla de
    conciliació compta. Sense T1, 0: el comptador no diu res que la llista no digui. Només llegeix:
    una línia sense estat encara (el crea `refresh` en obrir la pantalla) també és per conciliar."""
    if not has_perm(account, VIEW):
        return 0
    closed = StatementLineState.objects.exclude(status__in=OPEN).values("statement_line")
    return statement_lines().exclude(pk__in=closed).count()


def _recalculated(state) -> bool:
    """`refresh` només torna a calcular les línies obertes, i cap de «conciliació desfeta»."""
    return state is None or (state.status in OPEN and state.review_reason != Reason.UNDONE)


@transaction.atomic
def refresh() -> None:
    """Estat de totes les línies obertes. Idempotent: si res no ha canviat, no escriu res."""
    with connection.cursor() as cursor:  # dues actualitzacions alhora no es trepitgen
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [STATE_CHANGED])
    current = statement_lines()
    # Línies d'un extracte desfet: deixen de ser a conciliar, i la seva proposta també.
    for state in (
        StatementLineState.objects.filter(status__in=OPEN)
        .exclude(statement_line__in=current)
        .prefetch_related("proposed_charges")
    ):
        _apply(state, StatementLineState.Status.PENDING, "", [], created=False)
    # shortcut: recalcula totes les línies obertes a cada crida (centenars l'any); si en
    # fossin desenes de milers, que només recalculi les dels càrrecs que han canviat.
    lines = list(current.order_by("value_date", "pk"))
    states = {
        state.statement_line_id: state
        for state in StatementLineState.objects.filter(statement_line__in=current).prefetch_related(
            "proposed_charges"
        )
    }
    known = prefixes()
    found = {line.pk: references_in(line.concept, known) for line in lines}
    charges_by_reference = {
        row.reference: row.charge
        for row in TransferReference.objects.filter(
            reference__in={reference for refs in found.values() for reference in refs}
        ).select_related("charge")
    }
    single_charge_by_amount = {
        row["amount_cents"]: row["charge_id"]
        for row in Charge.objects.filter(
            status=Charge.Status.PENDING,
            amount_cents__in={line.amount_cents for line in lines if line.amount_cents > 0},
        )
        .values("amount_cents")
        .annotate(n=Count("pk"), charge_id=Max("pk"))
        if row["n"] == 1
    }
    settlement_for = _settlement_candidates(
        [line for line in lines if not found[line.pk] and _recalculated(states.get(line.pk))]
    )
    taken, new_plain = set(), []
    # Primer les línies amb referència: un càrrec ja proposat no compta per a les que no en
    # tenen (AMOUNT_ONLY).
    for line in sorted(lines, key=lambda line: not found[line.pk]):
        state = states.get(line.pk)
        if not _recalculated(state):
            continue
        settlement, candidates = None, settlement_for.get(line.pk)
        if candidates is None:
            status, reason, charges = _evaluate(
                line, found[line.pk], charges_by_reference, single_charge_by_amount, taken
            )
        elif isinstance(candidates, ProviderSettlement):
            status, reason, charges = StatementLineState.Status.PROPOSED, "", []
            settlement = candidates
        else:
            status, reason, charges = StatementLineState.Status.PENDING, AMBIGUOUS, []
        if state is None and _snapshot(status, reason, []) == PLAIN:
            new_plain.append(StatementLineState(statement_line=line))
            continue
        created = state is None
        _apply(
            state or StatementLineState(statement_line=line),
            status,
            reason,
            charges,
            created=created,
            settlement=settlement,
        )
    StatementLineState.objects.bulk_create(new_plain)


def _candidates(lines) -> dict:
    """{línia: (candidates, nomenades)} de les línies d'entrada (`lines`, obertes) que encaixen
    alguna liquidació rebuda del proveïdor: import exacte del net, dins la finestra (P-364) i
    sense una conciliació desfeta de la mateixa parella."""
    amounts = {line.amount_cents for line in lines if line.amount_cents > 0}
    received = list(
        ProviderSettlement.objects.filter(
            status=ProviderSettlement.Status.RECEIVED, net_cents__in=amounts
        ).exclude(source=ProviderSettlement.Source.REMITTANCE)  # la remesa la concilia el 05b
    )
    undone = set(
        Reconciliation.objects.filter(
            statement_line__in=lines, settlement__in=received, undo__isnull=False
        ).values_list("statement_line_id", "settlement_id")
    )
    found = {}
    for line in lines:
        candidates = [
            s
            for s in received
            if s.net_cents == line.amount_cents
            and s.settled_on <= line.value_date <= s.settled_on + timedelta(days=SETTLEMENT_DAYS)
            and (line.pk, s.pk) not in undone
        ]
        named = [
            s
            for s in candidates
            if len(s.external_id) >= NAMED_MIN
            and s.external_id.casefold() in line.concept.casefold()
        ]
        if candidates:
            found[line.pk] = (candidates, named)
    return found


def _settlement_candidates(lines) -> dict:
    """{línia: la liquidació que se li proposa, o la llista de candidates si no n'hi ha una de
    sola} (P-M04-F pas 2). Primer, la liquidació nomenada al concepte d'una sola línia és
    d'aquella línia i surt de les candidates de les altres; després, la resta per unicitat."""
    found = _candidates(lines)
    claims = Counter(n[0].pk for _c, n in found.values() if len(n) == 1)
    result = {pk: n[0] for pk, (_c, n) in found.items() if len(n) == 1 and claims[n[0].pk] == 1}
    taken = {s.pk for s in result.values()}
    rest = {}
    for pk, (candidates, named) in found.items():
        if pk not in result:
            left = [s for s in (named or candidates) if s.pk not in taken]
            if left:
                rest[pk] = left
    sole = Counter(c[0].pk for c in rest.values() if len(c) == 1)
    result.update({pk: c[0] if len(c) == 1 and sole[c[0].pk] == 1 else c for pk, c in rest.items()})
    return result


def settlement_choices(line, *, limit=None) -> list:
    """Les liquidacions que el tresorer pot casar amb la línia: la proposada o, si la línia és
    «a revisar» per ambigua, totes les seves candidates (revisió de la #212, punt 3). Llegeix
    l'estat desat; `settlements.confirm_line` el torna a calcular abans de moure res. `limit`
    retalla només la llista que es mostra: `confirm_line` no en passa cap."""
    state = (
        StatementLineState.objects.filter(statement_line=line, statement_line__in=statement_lines())
        .select_related("statement_line", "proposed_settlement")
        .first()
    )
    if state is None:
        return []
    if state.status == StatementLineState.Status.PROPOSED and state.proposed_settlement:
        return [state.proposed_settlement]
    if state.status == StatementLineState.Status.PENDING and state.review_reason == AMBIGUOUS:
        return _candidates([state.statement_line]).get(line.pk, ([], []))[0]
    if state.status == StatementLineState.Status.PENDING and state.statement_line.amount_cents > 0:
        # T-M04-12f (P-395): a mà, qualsevol liquidació rebuda amb el net exacte, fora de la
        # finestra (P-364) o ja desfeta amb aquesta línia, que no sigui a la proposta d'una altra.
        proposed = StatementLineState.objects.filter(
            status=StatementLineState.Status.PROPOSED, proposed_settlement__isnull=False
        ).values("proposed_settlement")
        return list(
            ProviderSettlement.objects.filter(
                status=ProviderSettlement.Status.RECEIVED,
                net_cents=state.statement_line.amount_cents,
            )
            .exclude(source=ProviderSettlement.Source.REMITTANCE)
            .exclude(pk__in=proposed)
            .order_by("-settled_on", "-pk")[:limit]  # `limit`, només per mostrar-les
        )
    return []


class ReconciliationRejected(ValidationError):
    """La línia no té cap proposta per confirmar, o ja està conciliada (CA-T10.3)."""


def _ensure_can_reconcile(by) -> None:
    if not has_perm(by, RECONCILE, write=True):
        raise Http404


@transaction.atomic
def confirm(line, *, by) -> Reconciliation:
    """Confirma la proposta de la línia (RN-T16: sempre un compte amb T4, mai el sistema).
    Abans la torna a calcular: si un càrrec ha canviat o la suma ja no és exacta, no hi ha
    proposta (CA-T10.2). Tot o res."""
    _ensure_can_reconcile(by)
    refresh()  # també agafa el pany: dues confirmacions de la mateixa línia no es trepitgen
    state = (
        StatementLineState.objects.select_for_update()
        .filter(statement_line=line)
        .select_related("statement_line")
        .first()
    )
    if state is not None and state.status == StatementLineState.Status.RECONCILED:
        raise ReconciliationRejected(_("Aquesta línia ja està conciliada."))
    if (
        state is None
        or state.status != StatementLineState.Status.PROPOSED
        or state.proposed_settlement_id  # es confirma amb `settlements.confirm_line`
    ):
        raise ReconciliationRejected(_("Aquesta línia no té cap proposta per confirmar."))
    ids = list(state.proposed_charges.values_list("pk", flat=True))
    # Una remesa es liquida sencera: amb un càrrec ja pagat, no es podria casar mai. Es mira abans
    # de bloquejar els càrrecs (qui casa la remesa els té i espera el pany de `refresh`) i després
    # (una remesa que s'ha creat mentrestant).
    at_the_bank = PaymentAttempt.objects.filter(
        charge__in=ids, status=PaymentAttempt.Status.SENT_TO_BANK
    )
    in_remittance = ReconciliationRejected(
        _("Un dels càrrecs és en una remesa: casa'n abans l'abonament.")
    )
    if at_the_bank.exists():
        raise in_remittance
    charges = list(Charge.objects.select_for_update().filter(pk__in=ids).order_by("pk"))
    if at_the_bank.exists():
        raise in_remittance
    if any(charge.status != Charge.Status.PENDING for charge in charges):
        raise ReconciliationRejected(_("Un dels càrrecs ja no està pendent."))
    return _reconcile(state, charges, by=by)


def proposed_charges(charge_ids) -> set[int]:
    """Els càrrecs que una línia de l'extracte ja proposa i que el tresorer encara no ha
    confirmat: pagats per transferència, si res no ho desmenteix."""
    return set(
        StatementLineState.objects.filter(
            status=StatementLineState.Status.PROPOSED, proposed_charges__in=charge_ids
        ).values_list("proposed_charges", flat=True)
    )


def _undecided():
    """Les línies d'entrada que el tresorer encara no ha decidit: ni conciliades ni excloses."""
    closed = StatementLineState.objects.exclude(status__in=OPEN)
    lines = statement_lines().filter(amount_cents__gt=0)
    return lines.exclude(pk__in=closed.values("statement_line"))


def names_the_charge(charge) -> bool:
    """MAN-76 (decisió 137): si una línia per decidir és d'aquest càrrec: en porta la referència
    (proposada, d'un import diferent, repetida...) o n'és una conciliació desfeta. Qui la crida fa
    abans `refresh`, sense cap càrrec bloquejat."""
    lines = _undecided()
    undone = Reconciliation.objects.filter(matched_charges=charge, undo__isnull=False)
    if lines.filter(pk__in=undone.values("statement_line")).exists():
        return True
    own = set(TransferReference.objects.filter(charge=charge).values_list("reference", flat=True))
    known = prefixes()
    concepts = lines.values_list("concept", flat=True)
    return any(own.intersection(references_in(concept, known)) for concept in concepts)


def may_have_arrived(charge) -> bool:
    """P-1266 (A; decisió 133): amb una transferència anunciada, també en cas de dubte: una línia
    per decidir del mateix import i sense cap proposta. Com `names_the_charge`."""
    proposed = StatementLineState.objects.filter(status=StatementLineState.Status.PROPOSED)
    doubtful = _undecided().exclude(pk__in=proposed.values("statement_line"))
    return names_the_charge(charge) or doubtful.filter(amount_cents=charge.amount_cents).exists()


def _flagged(charges):
    """Els càrrecs amb dues marques: `collecting`, un cobrament en curs que el pagaria per una
    altra banda (targeta o Bizum en curs o «a revisar», que potser ja s'ha cobrat, o una
    domiciliació d'una remesa enviada al banc; la transferència que s'espera no, que és la que es
    casa); `proposed`, a la proposta d'una línia."""
    attempts = PaymentAttempt.objects.filter(charge=OuterRef("pk"))
    S = PaymentAttempt.Status
    collecting = attempts.filter(
        Q(status=S.SENT_TO_BANK)
        | Q(status__in=[S.IN_PROGRESS, S.TO_REVIEW]) & ~Q(method=PaymentAttempt.Method.TRANSFER)
    )
    proposed = StatementLineState.objects.filter(
        status=StatementLineState.Status.PROPOSED, proposed_charges=OuterRef("pk")
    )
    return charges.annotate(collecting=Exists(collecting), proposed=Exists(proposed))


def match_problem(line, *, incoming=True) -> str:
    """Per què la línia no es pot casar a mà, o "" si es pot (d'entrada, pendent, d'un extracte
    vigent; amb moviments, `incoming=False`, també de sortida). Llegeix l'estat desat: `match` el
    torna a calcular abans de pagar res."""
    state = (
        StatementLineState.objects.filter(statement_line=line, statement_line__in=statement_lines())
        .select_related("statement_line")
        .first()
    )
    if state is not None and state.status == StatementLineState.Status.PROPOSED:
        return _("Aquesta línia ja té una proposta: revisa-la i confirma-la.")
    if not incoming:  # amb moviments també es casa una línia de sortida
        if state is None or state.status != StatementLineState.Status.PENDING:
            return _("Aquesta línia no està pendent: no es pot casar.")
        if state.statement_line.amount_cents == 0:
            return _("Aquesta línia no té cap import: no es pot casar.")
        return ""
    if (
        state is None
        or state.status != StatementLineState.Status.PENDING
        or state.statement_line.amount_cents <= 0
    ):
        return _("Aquesta línia no està pendent o no és d'entrada: no es pot casar.")
    return ""


def _matchable(line, charge_ids, *, lock):
    """(estat, càrrecs) d'un casament a mà, o `ReconciliationRejected`: una línia d'entrada
    pendent d'un extracte vigent i càrrecs pendents, sense cap cobrament en curs ni a cap altra
    proposta, que sumin exactament l'import (RN-T17, RN-T17b)."""
    if lock:  # bloqueja la línia i els càrrecs fins que acabi la transacció
        StatementLineState.objects.select_for_update().filter(statement_line=line).first()
        # Sempre en el mateix ordre: dos casaments alhora no es bloquegen l'un a l'altre.
        list(Charge.objects.select_for_update().filter(pk__in=set(charge_ids)).order_by("pk"))
    if problem := match_problem(line):
        raise ReconciliationRejected(problem)
    state = StatementLineState.objects.select_related("statement_line").get(statement_line=line)
    matched = list(_flagged(Charge.objects.filter(pk__in=set(charge_ids))).order_by("pk"))
    if not matched or len(matched) != len(set(charge_ids)):
        raise ReconciliationRejected(_("Tria un o més càrrecs pendents."))
    if any(charge.status != Charge.Status.PENDING for charge in matched):
        raise ReconciliationRejected(_("Un dels càrrecs ja no està pendent."))
    if any(charge.collecting for charge in matched):
        raise ReconciliationRejected(
            _("Un dels càrrecs té un cobrament en curs (targeta, Bizum o domiciliació).")
        )
    if any(charge.proposed for charge in matched):
        raise ReconciliationRejected(
            _("Un dels càrrecs ja és a la proposta d'una altra línia: confirma aquella.")
        )
    total = sum(charge.amount_cents for charge in matched)
    if total != state.statement_line.amount_cents:
        raise ReconciliationRejected(
            _("Els càrrecs sumen %(total)s i la línia és de %(amount)s: han de coincidir.")
            % {"total": euros(total), "amount": euros(state.statement_line.amount_cents)}
        )
    return state, matched


def check_match(line, charge_ids, *, by) -> list[Charge]:
    """Pas de revisió del casament a mà: les mateixes comprovacions que `match` sobre l'estat
    desat, sense pagar res ni recalcular les propostes."""
    _ensure_can_reconcile(by)
    return _matchable(line, charge_ids, lock=False)[1]


@transaction.atomic
def match(line, charge_ids, *, reason: str, by) -> Reconciliation:
    """Casar a mà (T-M04-12e; P-M04-E pas 3; LT2): el tresorer casa una línia pendent amb un o
    més càrrecs pendents que en sumen l'import exacte, amb motiu (P-337, 131: se salta la
    referència de la RN-T18). Després, el mateix que `confirm` (i es desfà amb `undo`), sense
    inventar cap referència que la línia no porti."""
    _ensure_can_reconcile(by)
    reason = (reason or "").strip()
    if not reason:
        raise ReconciliationRejected(_("Per casar una línia a mà cal escriure'n el motiu."))
    refresh()  # també agafa el pany
    # Primer sense bloquejar res, com `confirm`: qui casa una remesa té els càrrecs i espera el
    # pany de `refresh`.
    _matchable(line, charge_ids, lock=False)
    state, matched = _matchable(line, charge_ids, lock=True)
    return _reconcile(state, matched, by=by, manual=True, reason=reason)


def matchable_movements(line):
    """T-M04-12f (CA-T07.2; P-394): els moviments que la línia pot casar, del mateix sentit i
    d'import no més gran: d'un compte bancari, no anul·lats ni contramoviments, de cap liquidació
    i no casats amb una conciliació vigent (directament o pels seus càrrecs)."""
    live = Reconciliation.objects.filter(undo__isnull=True)
    through = Reconciliation.matched_movements.through.objects
    charges = Reconciliation.matched_charges.through.objects
    return (
        Movement.objects.filter(
            account__kind=TreasuryAccount.Kind.BANK,
            direction=Movement.Direction.IN if line.amount_cents > 0 else Movement.Direction.OUT,
            amount_cents__lte=abs(line.amount_cents),
            reversal__isnull=True,
            # Les potes d'una liquidació es casen amb la liquidació (P-366, 131).
            settlement__isnull=True,
        )
        .exclude(kind=Movement.Kind.REVERSAL)
        .exclude(pk__in=through.filter(reconciliation__in=live).values("movement"))
        # Només l'ingrés d'un càrrec conciliat: la seva devolució o el seu retorn sí que es casen.
        .exclude(
            kind=Movement.Kind.INCOME,
            payment__charge__in=charges.filter(reconciliation__in=live).values("charge"),
        )
    )


def _movements_matchable(line, movement_ids, *, lock):
    """(estat, moviments) d'un casament amb moviments, o `ReconciliationRejected`: una línia
    pendent d'un extracte vigent i moviments casables que en sumin exactament l'import (RN-T17)."""
    ids = set(movement_ids)
    if lock:
        StatementLineState.objects.select_for_update().filter(statement_line=line).first()
        list(Movement.objects.select_for_update().filter(pk__in=ids).order_by("pk"))
    if problem := match_problem(line, incoming=False):
        raise ReconciliationRejected(problem)
    state = StatementLineState.objects.select_related("statement_line").get(statement_line=line)
    matched = list(matchable_movements(state.statement_line).filter(pk__in=ids).order_by("pk"))
    if not matched or len(matched) != len(ids):
        raise ReconciliationRejected(_("Tria un o més moviments que encara no estiguin casats."))
    total = sum(movement.amount_cents for movement in matched)
    if total != abs(state.statement_line.amount_cents):
        raise ReconciliationRejected(
            _("Els moviments sumen %(total)s i la línia és de %(amount)s: han de coincidir.")
            % {"total": euros(total), "amount": euros(abs(state.statement_line.amount_cents))}
        )
    return state, matched


def check_match_movements(line, movement_ids, *, by) -> list[Movement]:
    """Pas de revisió del casament amb moviments, sense desar res."""
    _ensure_can_reconcile(by)
    return _movements_matchable(line, movement_ids, lock=False)[1]


@transaction.atomic
def match_movements(line, movement_ids, *, by) -> Reconciliation:
    """T-M04-12f (CA-T07.2; RN-T16, RN-T17): el tresorer casa una línia pendent amb un o més
    moviments que ja hi són (la pota d'entrada d'un traspàs, una despesa, un ingrés a mà...). Cap
    diner no es mou: només la conciliació i la línia «conciliada». Es desfà amb `undo`, que
    tampoc no toca els moviments (P-394)."""
    _ensure_can_reconcile(by)
    refresh()  # també agafa el pany
    state, matched = _movements_matchable(line, movement_ids, lock=True)
    reconciliation = Reconciliation.objects.create(
        statement_line=state.statement_line, confirmed_by=by
    )
    reconciliation.matched_movements.set(matched)
    _apply(state, StatementLineState.Status.RECONCILED, "", [], created=False, actor=by)
    audit.record(
        CONFIRMED,
        actor=by,
        target=reconciliation,
        details={
            "line": state.statement_line_id,
            "movements": [movement.pk for movement in matched],
            "amount_cents": state.statement_line.amount_cents,
            "manual": True,
        },
    )
    return reconciliation


def _reconcile(state, matched, *, by, manual=False, reason="") -> Reconciliation:
    """Pagament per transferència, ingrés al banc i avís al 01 de cada càrrec; conciliació i
    línia «conciliada». Dins la transacció de qui la crida."""
    line_date = state.statement_line.value_date
    if manual:  # només la referència que porta la línia (RN-T20: no se n'inventa cap)
        carried = set(references_in(state.statement_line.concept))
        found = TransferReference.objects.filter(charge__in=matched, reference__in=carried)
        references = {charge.pk: "" for charge in matched}
        references.update(found.values_list("charge_id", "reference"))
    else:
        references = {charge.pk: transfer_reference(charge) for charge in matched}
    for charge in matched:
        payment = record_payment(
            charge,
            method=Payment.Method.TRANSFER,
            origin="reconciliation",
            by=by,
            transfer_reference=references[charge.pk],
            # P-111 (095): el dia de valor de la línia, perquè el saldo quadri amb l'extracte.
            paid_at=timezone.make_aware(datetime.combine(line_date, time.min)),
        )
        services.record_income(payment, origin="reconciliation", by=by)
        fee = getattr(charge, "annual_fee", None)
        if fee is not None:
            members.on_fee_paid(fee.pk)
    reconciliation = Reconciliation.objects.create(
        statement_line=state.statement_line, confirmed_by=by
    )
    reconciliation.matched_charges.set(matched)
    _apply(state, StatementLineState.Status.RECONCILED, "", matched, created=False, actor=by)
    audit.record(
        CONFIRMED,
        actor=by,
        target=reconciliation,
        reason=reason,
        details={
            "line": state.statement_line_id,
            "charges": [charge.pk for charge in matched],
            "amount_cents": state.statement_line.amount_cents,
            **({"manual": True} if manual else {}),  # casada a mà (T-M04-12e)
        },
    )
    return reconciliation


@transaction.atomic
def undo(reconciliation: Reconciliation, *, reason: str, by) -> ReconciliationUndo:
    """Desfà una conciliació vigent amb motiu (RN-T19; 045; CA-T10.4 i CA-T10.5), tot o res:
    per a cada càrrec casat, el contramoviment de l'ingrés i «pagat → pendent» amb el pagament
    anul·lat (`charges.revert_paid_transfer`; el 05b hi reacciona sol); si és una quota, l'avís
    a qui edita les quotes, sense tocar el soci ni el carnet (P-110, opció per defecte). La línia
    torna a «pendent» i queda «a revisar» per «conciliació desfeta», sense cap proposta, fins que
    el tresorer la casa o l'exclou (P-113, 131)."""
    _ensure_can_reconcile(by)
    reason = (reason or "").strip()
    if not reason:
        raise ReconciliationRejected(_("Per desfer una conciliació cal escriure'n el motiu."))
    refresh()  # també agafa el pany
    reconciliation = Reconciliation.objects.select_for_update().get(pk=reconciliation.pk)
    if ReconciliationUndo.objects.filter(reconciliation=reconciliation).exists():
        raise ReconciliationRejected(_("Aquesta conciliació ja està desfeta."))
    matched = list(reconciliation.matched_charges.order_by("pk"))
    settlement = reconciliation.settlement
    if settlement is not None and settlement.source == ProviderSettlement.Source.REMITTANCE:
        raise ReconciliationRejected(
            _("Una remesa no es desfà: es corregeix amb un retorn o una devolució.")
        )
    if settlement is not None:
        _undo_settlement(settlement, reason, by)
        matched = []  # els cobraments ja eren pagats (targeta o Bizum) i no es toquen
    for charge in matched:
        transfers = [
            payment
            for payment in active_payments(charge)
            if payment.method == Payment.Method.TRANSFER
        ]
        if charge.status != Charge.Status.PAID or len(transfers) != 1:
            raise ReconciliationRejected(
                _("Un dels càrrecs ja no està pagat per aquesta transferència: no es pot desfer.")
            )
        income = Movement.objects.get(payment=transfers[0], kind=Movement.Kind.INCOME)
        services.reverse(income, reason=reason, by=by, origin=services.RECONCILIATION)
        revert_paid_transfer(charge, reason, by=by)
        fee = getattr(charge, "annual_fee", None)
        if fee is not None:
            member_fees.notify_fee_editors(fee, member_fees.NOTICE_TRANSFER_REVERTED)
    done = ReconciliationUndo.objects.create(
        reconciliation=reconciliation, reason=reason, undone_by=by
    )
    state = StatementLineState.objects.select_for_update().get(
        statement_line=reconciliation.statement_line_id
    )
    _apply(state, StatementLineState.Status.PENDING, Reason.UNDONE, [], created=False, actor=by)
    audit.record(
        UNDONE,
        actor=by,
        target=reconciliation,
        reason=reason,
        details={
            "line": reconciliation.statement_line_id,
            "charges": [c.pk for c in matched],
            # T-M04-12f (P-394): els moviments casats no es toquen; es corregeixen a part.
            "movements": list(reconciliation.matched_movements.values_list("pk", flat=True)),
        },
    )
    refresh()
    return done


def _undo_settlement(settlement, reason, by) -> None:
    """La liquidació torna a «rebuda» i les dues potes del traspàs del net es compensen amb motiu
    (RN-T25). Les comissions es queden: són dels cobraments, no de la línia, i en tornar-la a
    confirmar `record_fee` no les repeteix (P-365)."""
    settlement = ProviderSettlement.objects.select_for_update().get(pk=settlement.pk)
    legs = list(settlement.movements.filter(kind=Movement.Kind.TRANSFER, reversal__isnull=True))
    if settlement.status != ProviderSettlement.Status.RECONCILED or len(legs) != 2:
        raise ReconciliationRejected(_("Aquesta liquidació ja no està conciliada."))
    for leg in legs:
        services.reverse(leg, reason=reason, by=by, origin=services.RECONCILIATION)
    settlement.status = ProviderSettlement.Status.RECEIVED
    settlement.save(update_fields=["status"])


SEARCH_LIMIT = 20


def pending_charges(query: str) -> tuple[list[Charge], bool]:
    """Càrrecs pendents per casar a mà, els més recents primer: per referències de transferència
    (amb les variants que llegeix `references_in`) o números de soci, diversos separats per
    espais. Cap cerca per nom. Com a màxim `SEARCH_LIMIT`, i si n'hi ha més. Cada càrrec porta
    les marques de `_flagged`."""
    query = (query or "")[:200]
    numbers = [
        int(word)
        for word in re.split(r"[\s,;]+", query)
        if word.isascii() and word.isdigit() and len(word) < 10
    ]
    found = Q(person__member__member_number__in=numbers) | Q(
        pk__in=TransferReference.objects.filter(reference__in=references_in(query)).values("charge")
    )
    pending = Charge.objects.filter(found, status=Charge.Status.PENDING).select_related("person")
    charges = list(_flagged(pending).order_by("-pk")[: SEARCH_LIMIT + 1])
    return charges[:SEARCH_LIMIT], len(charges) > SEARCH_LIMIT


def has_live_reconciliations(sender, batch, **kwargs) -> bool:
    """V-06 (`bank_statement.reconciled_lines`): el lot té alguna línia amb una conciliació
    vigent, sense desfeta? Llavors l'extracte no es pot desfer."""
    return Reconciliation.objects.filter(statement_line__batch=batch, undo__isnull=True).exists()


def on_statement_changed(sender, batch, **kwargs) -> None:
    """CA-T09.1: les línies d'un extracte confirmat neixen amb estat; les d'un de desfet deixen
    de ser proposades."""
    refresh()


@transaction.atomic
def exclude(line, *, reason: str, by) -> StatementLineState:
    """CA-T12.1: estat «exclosa» amb el motiu, i res més: cap moviment, cap càrrec (RN-T14).
    Una línia pendent o proposada d'un extracte vigent (RN-T15; 097, P-192): la proposta es perd,
    sense res confirmat. Una línia exclosa només torna enrere amb `undo_exclusion`; `refresh()`
    no la toca."""
    if not has_perm(by, EXCLUDE, write=True):
        raise Http404
    reason = (reason or "").strip()
    if not reason:
        raise ReconciliationRejected(_("Per excloure una línia cal escriure'n el motiu."))
    refresh()  # també agafa el pany
    state = (
        StatementLineState.objects.select_for_update()
        .filter(statement_line=line, statement_line__in=statement_lines())
        .prefetch_related("proposed_charges")
        .first()
    )
    if state is None or state.status not in OPEN:
        raise ReconciliationRejected(
            _("Aquesta línia ja no està pendent ni proposada: no es pot excloure.")
        )
    state.exclusion_reason = reason
    _apply(
        state,
        StatementLineState.Status.EXCLUDED,
        "",
        [],
        created=False,
        actor=by,
        action=EXCLUDED,
        why=reason,
    )
    return state


@transaction.atomic
def undo_exclusion(line, *, reason: str, by) -> StatementLineState:
    """RN-T15 (097, P-192): una línia exclosa d'un extracte vigent torna a pendent amb el motiu,
    que queda al registre amb l'estat anterior (el motiu de l'exclusió és a l'entrada «exclosa»).
    Després, `refresh()` la torna a proposar si escau, i es torna l'estat desat. Amb T8."""
    if not has_perm(by, EXCLUDE, write=True):
        raise Http404
    reason = (reason or "").strip()
    if not reason:
        raise ReconciliationRejected(_("Per desfer l'exclusió cal escriure'n el motiu."))
    refresh()  # també agafa el pany
    state = (
        StatementLineState.objects.select_for_update()
        .filter(statement_line=line, statement_line__in=statement_lines())
        .first()
    )
    if state is None or state.status != StatementLineState.Status.EXCLUDED:
        raise ReconciliationRejected(_("Aquesta línia no està exclosa."))
    # El motiu de l'exclusió ja és a l'entrada «exclosa» (`reason`, que l'RGPD anonimitza):
    # no es copia a `details`, que no s'anonimitza.
    state.exclusion_reason = ""
    _apply(
        state,
        StatementLineState.Status.PENDING,
        "",
        [],
        created=False,
        actor=by,
        action=EXCLUSION_UNDONE,
        why=reason,
    )
    refresh()  # la torna a proposar, o a marcar «a revisar», si escau
    state.refresh_from_db()
    return state


def to_review():
    """CA-T13.1: les línies obertes d'un extracte vigent marcades «a revisar», per data."""
    return (
        StatementLineState.objects.filter(
            to_review=True, status__in=OPEN, statement_line__in=statement_lines()
        )
        .select_related("statement_line")
        .order_by("statement_line__value_date", "statement_line__pk")
    )
