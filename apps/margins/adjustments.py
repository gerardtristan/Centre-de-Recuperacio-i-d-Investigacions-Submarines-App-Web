"""«Ajustos posteriors» de l'informe per departament (ENC-094; RN-M09-04, 07, 16 i 24; L-M09-02;
CA-M09-11, 22 i 25): el que ha entrat dins el període per a activitats ja tancades. El marge
congelat no canvia, i la suma dels informes de tots els períodes és el marge real d'ara.

Què hi compta, amb signe i una sola vegada:
- els moviments de la 04 lligats a l'activitat (els de `services.activity_movements`) i els seus
  contramoviments, per la data de valor;
- els repartiments, el dia que es fan, i l'anul·lació de la despesa, el dia del contramoviment (o,
  si no estava pagada, el dia que s'anul·la);
- de les factures de lloguer, només la diferència amb l'estimació ja congelada (RN-M09-04).

Res del que ja és dins el marge congelat hi surt; i res no compta abans del tancament: el que hi
entra després amb una data anterior compta el dia del tancament.

shortcut: si s'és dins el marge ho diuen les hores (`recorded_at` i `closed_at`): un moviment
apuntat durant els mil·lisegons d'un tancament pot quedar mal comptat. Si mai passa, cal desar al
marge congelat quins moviments inclou."""

import datetime
from collections import defaultdict

from django.db.models import Q
from django.utils import timezone

from apps.expenses.models import Expense, ExpenseAllocation, OtherIncome
from apps.treasury.models import Movement

from . import services
from .models import Period

FROZEN = datetime.date.min  # el dia del que ja és dins el marge congelat


class _Closing:
    """Un marge congelat vigent i quan es va tancar per primera vegada l'activitat."""

    def __init__(self, snapshot, first_closed_at):
        self.closed_on = timezone.localdate(first_closed_at)
        self.frozen_at = snapshot.closed_at
        # Un marge recalculat no inclou els moviments posteriors al període reobert (RN-M09-24).
        self.until = datetime.date.max
        if snapshot.supersedes_id:
            period = Period.objects.filter(
                starts_on__lte=self.closed_on, ends_on__gte=self.closed_on
            ).first()
            self.until = period.ends_on if period else self.until
        rental = snapshot.breakdown.get("rental", {})
        self.rental_estimate = rental.get("cents", 0) - rental.get("deviation_cents", 0)

    def day(self, day, recorded_at, until=datetime.date.max):
        """El dia que compta: `FROZEN` si ja és dins el marge."""
        if recorded_at <= self.frozen_at and day <= until:
            return FROZEN
        return max(day, self.closed_on)


def _movements(closings, ends_on):
    """(dia, cèntims amb signe) dels moviments lligats i dels seus contramoviments."""
    charges = {}
    for model, path in services.CHARGES:
        rows = model.objects.filter(**{f"{path}__in": closings}, charge__isnull=False)
        charges.update(rows.values_list("charge", path))
    others = dict(
        OtherIncome.objects.filter(activity__in=closings).values_list("movement", "activity")
    )
    rows = Movement.objects.filter(
        Q(payment__charge__in=charges) | Q(pk__in=others)
        | Q(reverses__payment__charge__in=charges) | Q(reverses__in=others),
        value_date__lte=ends_on,
    ).values_list(
        "payment__charge", "pk", "reverses__payment__charge", "reverses",
        "direction", "amount_cents", "value_date", "recorded_at",
    )  # fmt: skip
    for charge, pk, reversed_charge, reversed_pk, direction, cents, day, recorded_at in rows:
        activity = (
            charges.get(charge) or others.get(pk)
            or charges.get(reversed_charge) or others[reversed_pk]
        )  # fmt: skip
        closing = closings[activity]
        sign = 1 if direction == Movement.Direction.IN else -1
        yield closing.day(day, recorded_at, closing.until), sign * cents


def _allocations(closings):
    """(activitat, és de lloguer, dia, cèntims, +1 o -1): cada repartiment i cada anul·lació."""
    rows = ExpenseAllocation.objects.filter(activity__in=closings).select_related(
        "expense__category", "expense__annulment__reversal_movement"
    )
    for row in rows:
        closing, expense = closings[row.activity_id], row.expense
        rental = expense.category.is_material_rental
        entered = closing.day(timezone.localdate(row.created_at), row.created_at)
        yield row.activity_id, rental, entered, row.amount_cents, 1
        if expense.status == Expense.Status.ANNULLED:
            annulment = expense.annulment
            reversal = annulment.reversal_movement
            day = reversal.value_date if reversal else timezone.localdate(annulment.annulled_at)
            left = max(entered, closing.day(day, annulment.annulled_at))
            yield row.activity_id, rental, left, -row.amount_cents, -1


def _rental_cost(events, day, estimate) -> int:
    """RN-M09-04: les factures vives aquell dia o, si no n'hi ha cap, l'estimació."""
    live = [(cents, count) for when, cents, count in events if when <= day]
    return sum(c for c, _ in live) if sum(n for _, n in live) else estimate


def later_adjustments(margins, starts_on, ends_on) -> int:
    """Cèntims amb signe entrats dins el període (dates incloses). `margins`: parelles (marge
    congelat vigent, data i hora del primer tancament)."""
    closings = {
        snapshot.activity_id: _Closing(snapshot, first)
        for snapshot, first in margins
        if timezone.localdate(first) <= ends_on
    }
    if not closings:
        return 0
    total = sum(c for day, c in _movements(closings, ends_on) if starts_on <= day <= ends_on)
    rentals = defaultdict(list)
    for activity, rental, day, cents, count in _allocations(closings):
        if rental:
            rentals[activity].append((day, cents, count))
        elif starts_on <= day <= ends_on:
            total -= cents
    before = starts_on - datetime.timedelta(days=1)
    for activity, events in rentals.items():
        estimate = closings[activity].rental_estimate
        total += _rental_cost(events, before, estimate) - _rental_cost(events, ends_on, estimate)
    return total
