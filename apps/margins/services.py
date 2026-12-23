"""Marge d'una activitat amb les dades dels mòduls (T-M09-11; RN-M09-01 a 06; RN-M02-43).

- **Previst:** inscripcions vives del 02, costos previstos, repartiments de despeses (T-M09-07)
  com a costos reals i cost de material previst.
- **Real** (RN-M09-02 a 04): ingressos de la 04 dels càrrecs de les inscripcions i de les classes de
  reforç menys les seves devolucions i retorns (un moviment anul·lat no compta, RN-T25), altres
  ingressos directes, comissions d'aquests cobraments, repartiments i participants del 02
  (assistents o confirmades).
- **Altres ingressos directes** (RN-M09-03; ENC-088): el lloguer cobrat al participant (RN-M03-11) i
  els ingressos del 09 amb l'activitat (patrocinis). Mai un ajut (RN-M09-08).
- **Material** (RN-M09-04 i 05; RN-M03-10; T-M09-11b): el lloguer és la factura del centre
  repartida a l'activitat (categories `is_material_rental`) i, mentre no n'hi ha, l'estimació del
  03; mai totes dues. El cost de material és el cost d'ús del material del club del 03.

Lectura: qui el mostra comprova MG6."""

from django.db.models import Count, Q, Sum

from apps.activities import attendance
from apps.activities.models import Activity, Enrolment, ReinforcementRequest
from apps.core.models import Charge
from apps.equipment.costs import activity_material_cost
from apps.equipment.models import EquipmentAssignment
from apps.expenses.allocation import allocated_costs, rental_invoiced
from apps.expenses.models import OtherIncome
from apps.treasury.models import Movement

from . import calc
from .planned import planned_costs

# Els càrrecs d'una activitat, amb el camí fins a ella. RN-M09-02: amb origen `activities`, la
# inscripció i el reforç; RN-M09-03: el lloguer de material.
ENROLMENT_CHARGES = ((Enrolment, "activity"), (ReinforcementRequest, "enrolment__activity"))
CHARGES = (*ENROLMENT_CHARGES, (EquipmentAssignment, "activity"))


def _reinforcement_charges(activity):
    return ReinforcementRequest.objects.filter(
        enrolment__activity=activity, charge__isnull=False
    ).values("charge")


def _live_enrolments(activity) -> tuple[int, int]:
    """(Preus de les inscripcions vives en cèntims, nombre d'inscripcions vives), RN-M09-06: les
    pendents de pagament i les confirmades (pagades o gratuïtes), i els seus reforços confirmats,
    que són un càrrec «inscripció» més (RN-M02-15), pendents o pagats."""
    alive = (Enrolment.Status.PENDING_PAYMENT, Enrolment.Status.CONFIRMED)
    live = Enrolment.objects.filter(activity=activity, status__in=alive).aggregate(
        cents=Sum("price_cents"), n=Count("id")
    )
    reinforcement = Charge.objects.filter(
        pk__in=_reinforcement_charges(activity).filter(enrolment__status__in=alive),
        status__in=(Charge.Status.PENDING, Charge.Status.PAID),
    ).aggregate(cents=Sum("amount_cents"))
    return (live["cents"] or 0) + (reinforcement["cents"] or 0), live["n"]


def activity_margin(activity: Activity, kind: str = calc.FORECAST) -> calc.Margin:
    """`margins.activity_margin` (M09-8). Al previst: inscripcions vives, costos previstos per
    categoria, cost de material previst del 02 per participant (RN-M02-43) i, quan n'hi hagi,
    els altres ingressos directes, els costos i les comissions reals."""
    if kind == calc.REAL:
        return calc.compute(real_inputs(activity), calc.REAL)
    income, participants = _live_enrolments(activity)
    _, other_income, commissions = _incomes(activity, activity_movements(activity))
    per_participant = activity.material_cost_cents
    material = activity_material_cost(activity)
    return calc.compute(
        calc.MarginInputs(
            enrolments_cents=income,
            other_direct_income_cents=other_income,
            commissions_cents=commissions,
            real_costs_cents=allocated_costs(activity),
            planned_costs_cents=planned_costs(activity),
            rental_invoiced_cents=rental_invoiced(activity),
            rental_estimated_cents=material.rental_cost_estimated_cents,
            # RN-M02-43: el previst del 02 només mentre no hi ha cost real del material del club.
            material_real_cents=material.club_use_cents or None,
            material_planned_cents=(
                None if per_participant is None else per_participant * participants
            ),
            participants=participants,
        ),
        calc.FORECAST,
    )


def _of_charges(activity, sources) -> Q:
    """Els moviments dels cobraments d'aquests càrrecs de l'activitat."""
    query = Q()
    for model, path in sources:
        rows = model.objects.filter(**{path: activity}, charge__isnull=False)
        query |= Q(payment__charge__in=rows.values("charge"))
    return query


def activity_movements(activity, *, until=None):
    """Els moviments vigents de la 04 lligats a l'activitat, cadascun una vegada: cobraments de les
    inscripcions i dels reforços (RN-M09-02) i altres ingressos directes (RN-M09-03). Amb `until`,
    els entrats i vigents aquell dia: una anul·lació posterior és del seu període (RN-T29)."""
    others = OtherIncome.objects.filter(activity=activity)
    in_force = Q(reversal__isnull=True)
    if until is not None:
        in_force = Q(value_date__lte=until) & (in_force | Q(reversal__value_date__gt=until))
    return Movement.objects.filter(
        _of_charges(activity, CHARGES) | Q(pk__in=others.values("movement")),
        in_force,
    ).exclude(kind=Movement.Kind.REVERSAL)


def signed_income(movements) -> tuple[int, int]:
    """(Ingressos menys devolucions i retorns, comissions), en cèntims."""
    K = Movement.Kind
    totals = movements.aggregate(
        income=Sum("amount_cents", filter=Q(kind__in=(K.INCOME, K.OTHER_INCOME))),
        back=Sum("amount_cents", filter=Q(kind__in=(K.REFUND, K.RETURN))),
        fees=Sum("amount_cents", filter=Q(kind=K.FEE)),
    )
    return (totals["income"] or 0) - (totals["back"] or 0), totals["fees"] or 0


def _incomes(activity, movements) -> tuple[int, int, int]:
    """(Inscripcions, altres ingressos directes, comissions) d'aquests moviments, en cèntims."""
    total, commissions = signed_income(movements)
    enrolments, _ = signed_income(movements.filter(_of_charges(activity, ENROLMENT_CHARGES)))
    return max(enrolments, 0), max(total - enrolments, 0), commissions


def real_inputs(activity, *, until=None) -> calc.MarginInputs:
    """Amb `until` (un període reobert), el que hi havia aquell dia: ni els moviments posteriors ni
    les anul·lacions posteriors, tampoc les d'una despesa (RN-T29)."""
    enrolments, other_income, commissions = _incomes(
        activity, activity_movements(activity, until=until)
    )
    material = activity_material_cost(activity)
    return calc.MarginInputs(
        enrolments_cents=enrolments,
        other_direct_income_cents=other_income,
        real_costs_cents=allocated_costs(activity, until=until),
        commissions_cents=commissions,
        rental_invoiced_cents=rental_invoiced(activity, until=until),
        rental_estimated_cents=material.rental_cost_estimated_cents,
        material_real_cents=material.club_use_cents,
        participants=attendance.participants(activity),
    )
