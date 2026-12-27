"""Repartiment d'una despesa entre activitats (T-M09-07; P-M09-B; RN-M09-10; CA-M09-04, 05 i 06;
MG3). Cap altra app escriu aquests models.

- **Per participants:** proporcional als assistents de cada activitat; sense llista, a les
  inscripcions confirmades (`activities.attendance.participants`; [A validar: tresorer, S-M09-02]).
- **A parts iguals** o **a mà** (el tresorer corregeix la proposta).
- **Arrodoniment (VT-05):** cada part a la baixa i els cèntims que sobren, un a un, a les
  activitats amb més participants; en empat, la més antiga (data d'inici i, després, la creada
  abans).
- La suma no passa mai de l'import (`AllocationExceedsAmount`); el que no es reparteix queda al
  departament de la despesa, sense activitat.
- Tornar a repartir substitueix el repartiment anterior; una activitat que ja hi era conserva la
  data del seu, i el registre guarda l'anterior i el nou.
  Si alguna part ja és d'una activitat tancada (marge congelat), no es torna a repartir, excepte
  mentre el seu període és reobert: l'error es corregeix i el marge es recalcula (RN-M09-16).
- Una activitat cancel·lada també en rep (RN-M09-32): la factura de cancel·lació del centre.
"""

from django.db import transaction
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce, TruncDate
from django.utils.translation import gettext as _

from apps.activities import attendance
from apps.core import audit
from apps.margins.models import MarginSnapshot
from apps.margins.periods import reopened_activities

from .models import Expense, ExpenseAllocation
from .services import ExpenseRejected, _require

ALLOCATE = "expenses.allocate"  # MG3
ALLOCATED = "expenses.expense_allocated"
M = ExpenseAllocation.Method


class AllocationExceedsAmount(ExpenseRejected):
    """La suma dels repartiments passa de l'import de la despesa (CA-M09-06)."""


def split(amount_cents: int, weights, order) -> list[int]:
    """Reparteix `amount_cents` en parts proporcionals a `weights` (enters ≥ 0, suma > 0). Cada
    part a la baixa; els cèntims que sobren, un a un, segons `order` (índexs per prioritat)."""
    total = sum(weights)
    parts = [amount_cents * w // total for w in weights]
    for i in order[: amount_cents - sum(parts)]:
        parts[i] += 1
    return parts


def propose(expense, activities, method) -> dict:
    """Els imports que proposa el sistema per participants o a parts iguals (P-M09-B pas 2)."""
    activities = list(dict.fromkeys(activities))
    if not activities:
        raise ExpenseRejected(_("Cal triar almenys una activitat."))
    people = [attendance.participants(a) for a in activities]
    if method == M.PARTICIPANTS:
        weights = people
        if not sum(weights):
            raise ExpenseRejected(_("Cap d'aquestes activitats no té participants."))
    elif method == M.EQUAL:
        weights = [1] * len(activities)
    else:
        raise ExpenseRejected(_("Criteri de repartiment desconegut."))
    order = sorted(
        range(len(activities)),
        key=lambda i: (-people[i], activities[i].starts_on, activities[i].pk),
    )
    return dict(zip(activities, split(expense.amount_cents, weights, order), strict=True))


def is_final(expense) -> bool:
    """RN-M09-07: el que ja és dins un marge congelat no es toca, si el període no s'ha reobert. Una
    cancel·lada no passa a «tancada»: ho diu el marge congelat (L-M09-04)."""
    frozen = MarginSnapshot.objects.values("activity")
    return (
        ExpenseAllocation.objects.filter(expense=expense)
        .filter(Q(activity__status="closed") | Q(activity__in=frozen))
        .exclude(activity__in=reopened_activities())
        .exists()
    )


@transaction.atomic
def allocate(expense, activities, method, *, by, amounts=None) -> list[ExpenseAllocation]:
    """`expenses.allocate` (M09-8). Per participants o a parts iguals, els imports de `propose`;
    a mà, `amounts` ({activitat: cèntims}). Substitueix el repartiment anterior."""
    _require(by, ALLOCATE)
    expense = Expense.objects.select_for_update().get(pk=expense.pk)
    if expense.status == Expense.Status.ANNULLED:
        raise ExpenseRejected(_("Una despesa anul·lada no es reparteix."))
    if method == M.MANUAL:
        parts = dict(amounts or {})
        if not parts:
            raise ExpenseRejected(_("Cal triar almenys una activitat."))
        if any(isinstance(v, bool) or not isinstance(v, int) for v in parts.values()):
            raise ExpenseRejected(_("Cada import ha de ser un enter de cèntims."))
    else:
        parts = propose(expense, activities, method)
    if any(v <= 0 for v in parts.values()):
        raise ExpenseRejected(_("Cada activitat ha de rebre un import més gran que zero."))
    if sum(parts.values()) > expense.amount_cents:
        raise AllocationExceedsAmount(_("La suma dels repartiments passa de l'import."))
    current = ExpenseAllocation.objects.filter(expense=expense)
    if is_final(expense):
        raise ExpenseRejected(
            _("Aquesta despesa ja és al marge d'una activitat tancada: no es torna a repartir.")
        )
    old = {str(a.activity_id): a.amount_cents for a in current}
    current.exclude(activity__in=list(parts)).delete()
    # Una part que es corregeix conserva `created_at`: la correcció compta al període on es va
    # repartir (RN-M09-16), i qui l'ha feta és al registre.
    rows = ExpenseAllocation.objects.bulk_create(
        [
            ExpenseAllocation(
                expense=expense, activity=activity, amount_cents=cents, method=method, created_by=by
            )
            for activity, cents in parts.items()
        ],
        update_conflicts=True,
        unique_fields=["expense", "activity"],
        update_fields=["amount_cents", "method"],
    )
    audit.record(
        ALLOCATED,
        actor=by,
        target=expense,
        field="allocations",
        old=old or None,
        new={str(a.pk): cents for a, cents in parts.items()},
        details={"method": method},
    )
    return rows


def _live_allocations(activity, until=None):
    """Amb `until`, també els de les despeses anul·lades després d'aquell dia (RN-T29): la data del
    contramoviment o, si no estaven pagades, el dia que es van anul·lar."""
    rows = ExpenseAllocation.objects.filter(activity=activity)
    live = ~Q(expense__status=Expense.Status.ANNULLED)
    if until is None:
        return rows.filter(live)
    annulled_on = Coalesce(
        "expense__annulment__reversal_movement__value_date",
        TruncDate("expense__annulment__annulled_at"),
    )
    return rows.alias(annulled_on=annulled_on).filter(live | Q(annulled_on__gt=until))


def allocated_costs(activity, *, until=None) -> dict[str, int]:
    """Categoria → cèntims repartits a l'activitat (costos reals per al marge, RN-M09-04), sense
    les factures dels centres de lloguer (`rental_invoiced`). Les anul·lades no compten."""
    rows = (
        _live_allocations(activity, until)
        .filter(expense__category__is_material_rental=False)
        .values_list("expense__category__name")
        .annotate(total=Sum("amount_cents"))
    )
    return dict(rows)


def rental_invoiced(activity, *, until=None) -> int | None:
    """Cèntims de les factures dels centres de lloguer repartits a l'activitat, o `None` si encara
    no n'hi ha cap (RN-M03-10: mentrestant, el 09 fa servir l'estimació del 03)."""
    rows = _live_allocations(activity, until).filter(expense__category__is_material_rental=True)
    return rows.aggregate(total=Sum("amount_cents"))["total"]
