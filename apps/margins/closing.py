"""Tancament econòmic d'una activitat i marge congelat (T-M09-12; P-M09-D pas 5; RN-M09-07 i 12;
CA-M09-10 i 11; MG7).

- `close_activity(activitat, by=…)`: només amb MG7 (el tresorer i l'administrador). Es rebutja
  amb els motius si el 02 (`closing_blockers`, també el material pendent del 03) o el 09 (despeses
  repartides a l'activitat sense factura, RN-M09-12) tenen res pendent. Si no, calcula el marge
  real, el congela (`MarginSnapshot`, només INSERT) i crida `activities.mark_closed`, tot en una
  sola transacció. Una activitat cancel·lada també es tanca, amb la pèrdua (L-M09-04): continua
  «cancel·lada» i el que diu que és tancada és el marge congelat.
- `later_adjustments(snapshot)`: el que ha entrat després del tancament (devolucions, comissions o
  repartiments tardans) i el que s'ha anul·lat. El marge congelat no canvia: surt al costat com a
  «ajust posterior» i compta al període on entra (CA-M09-11).

Substituir el marge d'un període reobert és a `period_closing.recompute_margin` (T-M09-16).
"""

from dataclasses import dataclass

from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.activities import closing as activities
from apps.activities.states import InvalidTransition
from apps.core import audit
from apps.core.permission_catalog import SCOPE_ALL
from apps.core.permissions import scope_for
from apps.expenses.services import without_invoice

from . import calc, services
from .models import MarginSnapshot

CLOSE = "expenses.margin.close_activity"  # MG7
ACTIVITY_CLOSED = "margins.activity_closed"
ClosingBlocked = activities.ClosingBlocked


def blockers(activity) -> list[str]:
    """Els motius del 02 i del 09 que impedeixen tancar l'activitat, sense dades personals."""
    reasons = activities.closing_blockers(activity)
    missing = without_invoice().filter(allocations__activity=activity).distinct().count()
    if missing:
        reasons.append(
            ngettext(
                "Hi ha %(count)s despesa repartida a l'activitat sense factura.",
                "Hi ha %(count)s despeses repartides a l'activitat sense factura.",
                missing,
            )
            % {"count": missing}
        )
    return reasons


def close_activity(activity, *, by, now=None, request=None) -> MarginSnapshot:
    """`margins.close_activity` (M09-8)."""
    if scope_for(by, CLOSE) != SCOPE_ALL:
        raise Http404
    reasons = blockers(activity)
    if reasons:
        raise ClosingBlocked(reasons)
    now = now or timezone.now()
    with transaction.atomic():
        # Bloqueja l'activitat i torna a comprovar els motius del 02 dins la transacció.
        activities.mark_closed(activity, actor=by, now=now, request=request)
        if current(activity) is not None:  # una cancel·lada no canvia d'estat en tancar-la
            raise InvalidTransition(_("Aquesta activitat ja és tancada econòmicament."))
        late = blockers(activity)  # una despesa sense factura repartida mentrestant
        if late:
            raise ClosingBlocked(late)
        margin = calc.compute(services.real_inputs(activity), calc.REAL)
        snapshot = MarginSnapshot.objects.create(
            activity=activity,
            income_enrolments_cents=margin.income_enrolments_cents,
            other_direct_income_cents=margin.other_direct_income_cents,
            direct_costs_cents=margin.direct_costs_cents,
            material_cost_cents=margin.material_cost_cents,
            margin_cents=margin.margin_cents,
            margin_pct_tenths=margin.margin_pct_tenths,
            participants=margin.participants,
            breakdown=margin.breakdown,
            closed_by=by,
            closed_at=now,
        )
        audit.record(
            ACTIVITY_CLOSED,
            actor=by,
            target=snapshot,
            new=margin.margin_cents,
            details={"activity": activity.pk},
            request=request,
        )
    return snapshot


def current(activity) -> MarginSnapshot | None:
    """El marge congelat vigent (el que no és substituït)."""
    return MarginSnapshot.objects.filter(activity=activity, superseded_by__isnull=True).first()


@dataclass(frozen=True)
class LaterAdjustments:
    income_cents: int  # inscripcions i altres ingressos directes, menys devolucions
    commissions_cents: int
    costs_cents: int  # repartiments i lloguer

    @property
    def margin_effect_cents(self) -> int:
        return self.income_cents - self.commissions_cents - self.costs_cents


def later_adjustments(snapshot) -> LaterAdjustments:
    """«Ajust posterior» (RN-M09-07): el marge real d'ara menys el congelat. Així hi surt també el
    que s'ha anul·lat (un moviment, T-M04-08, o una despesa), els moviments tardans que un marge
    recalculat no inclou i, d'una factura tardana de lloguer, només la diferència amb
    l'estimació que ja hi era (RN-M09-04)."""
    now = calc.compute(services.real_inputs(snapshot.activity), calc.REAL)
    fees, frozen_fees = (m.breakdown.get("commissions_cents", 0) for m in (now, snapshot))
    return LaterAdjustments(
        income_cents=now.income_enrolments_cents + now.other_direct_income_cents
        - snapshot.income_enrolments_cents - snapshot.other_direct_income_cents,
        commissions_cents=fees - frozen_fees,
        costs_cents=(now.direct_costs_cents - fees) - (snapshot.direct_costs_cents - frozen_fees),
    )  # fmt: skip
