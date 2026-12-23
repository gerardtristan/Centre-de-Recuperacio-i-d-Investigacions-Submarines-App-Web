"""Informes per departament, subtipus i projecte, i CSV (T-M09-14; P-M09-E; RN-M09-08; S-M09-06;
CA-M09-20). Només lectura: qui els mostra comprova MG8.

Un departament mostra per separat la suma dels marges de les seves activitats tancades i les
despeses sense activitat (S-M09-06); els ajuts surten en una línia pròpia i mai dins el marge
d'una activitat (RN-M09-08). El que entra dins el període per a una activitat ja tancada surt a
«Ajustos posteriors» (`adjustments`; RN-M09-07, CA-M09-11 i 25)."""

import csv
import datetime
import io
from collections.abc import Mapping
from dataclasses import dataclass, field

from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.activities.models import Activity
from apps.expenses.models import Expense, ExpenseAllocation, OtherIncome

from .adjustments import later_adjustments
from .models import MarginSnapshot

GROUPS = ("activity", "subtype", "project")


@dataclass(frozen=True)
class DepartmentReport:
    department: str
    activity_margins_cents: Mapping[str, int]  # activitat (o subtipus, o projecte) → marge
    expenses_without_activity_cents: int
    grants_cents: int
    other_income_cents: int
    # Agrupat per activitat: el nom de la fila → l'activitat, per enllaçar-ne el marge (ENC-045).
    activities: Mapping[str, Activity] = field(default_factory=dict)
    # Amb signe: el que ha entrat per a les activitats ja tancades (CA-M09-11 i 25).
    later_adjustments_cents: int = 0

    @property
    def margins_total_cents(self) -> int:
        return sum(self.activity_margins_cents.values())

    @property
    def total_cents(self) -> int:
        return (
            self.margins_total_cents
            + self.later_adjustments_cents
            - self.expenses_without_activity_cents
            + self.grants_cents
            + self.other_income_cents
        )


def _label(activity, group_by) -> str:
    if group_by == "subtype":
        return activity.subtype.name if activity.subtype_id else _("Sense subtipus")
    if group_by == "project":
        return activity.project.name if activity.project_id else _("Sense projecte")
    # El número la fa única: dues sortides poden tenir el mateix títol i el mateix dia.
    return f"{activity.title} ({activity.starts_on:%d/%m/%Y}, núm. {activity.pk})"


def first_closed_at(snapshot):
    """Un marge recalculat en reobrir el període (T-M09-16) és del període del tancament
    original."""
    while snapshot.supersedes_id:
        snapshot = snapshot.supersedes
    return snapshot.closed_at


def _current_margins(department) -> list[tuple[MarginSnapshot, datetime.datetime]]:
    """Els marges congelats vigents (T-M09-12) del departament, amb quan es va tancar l'activitat
    per primera vegada."""
    snapshots = (
        MarginSnapshot.objects.filter(activity__department=department, superseded_by__isnull=True)
        .select_related("activity__subtype", "activity__project")
        .order_by("activity__starts_on", "pk")
    )
    return [(snapshot, first_closed_at(snapshot)) for snapshot in snapshots]


def _frozen_margins(
    current, starts_on, ends_on, group_by="activity"
) -> tuple[dict[str, int], dict[str, Activity]]:
    """Els de les activitats tancades dins el període, per activitat, subtipus o projecte
    (P-M09-E). Per activitat, també quina és."""
    if group_by not in GROUPS:
        raise ValueError(f"agrupació desconeguda: {group_by}")
    margins: dict[str, int] = {}
    activities: dict[str, Activity] = {}
    for snapshot, closed_at in current:
        if starts_on <= timezone.localdate(closed_at) <= ends_on:
            key = _label(snapshot.activity, group_by)
            margins[key] = margins.get(key, 0) + snapshot.margin_cents
            if group_by == "activity":
                activities[key] = snapshot.activity
    return margins, activities


def _received(incomes, starts_on, ends_on) -> int:
    """Els ingressos entrats dins el període menys els anul·lats dins el període: cada
    contramoviment compta amb la seva data i un període tancat no canvia (RN-T25 i RN-T29)."""
    period = (starts_on, ends_on)
    totals = incomes.aggregate(
        entered=Sum("amount_cents", filter=Q(movement__value_date__range=period)),
        annulled=Sum("amount_cents", filter=Q(movement__reversal__value_date__range=period)),
    )
    return (totals["entered"] or 0) - (totals["annulled"] or 0)


def _without_activity(expenses) -> int:
    """La part que no és de cap activitat: la repartida (T-M09-07) ja és dins el marge de cada
    una, o als ajustos posteriors si ja era tancada."""
    allocated = ExpenseAllocation.objects.filter(expense__in=expenses)
    spent, parts = (rows.aggregate(t=Sum("amount_cents"))["t"] for rows in (expenses, allocated))
    return (spent or 0) - (parts or 0)


def department_report(department, starts_on, ends_on, group_by="activity") -> DepartmentReport:
    """`margins.department_report` (M09-8) per a un període (dates incloses). Les despeses
    pagades compten per la data de valor del pagament i les anul·lades es resten el dia del
    contramoviment, com els ingressos: un període tancat no canvia (RN-M09-11 i RN-T29)."""
    period = (starts_on, ends_on)
    expenses = Expense.objects.filter(department=department)
    paid = expenses.filter(paid_movement__value_date__range=period)
    annulled = expenses.filter(annulment__reversal_movement__value_date__range=period)
    # Els que porten l'activitat ja són dins el seu marge (RN-M09-03): aquí, només la resta.
    incomes = OtherIncome.objects.filter(department=department, activity__isnull=True)
    is_grant = Q(kind=OtherIncome.Kind.GRANT)
    current = _current_margins(department)
    margins, activities = _frozen_margins(current, starts_on, ends_on, group_by)
    return DepartmentReport(
        department=department.name,
        activity_margins_cents=margins,
        expenses_without_activity_cents=_without_activity(paid) - _without_activity(annulled),
        grants_cents=_received(incomes.filter(is_grant), starts_on, ends_on),
        other_income_cents=_received(incomes.exclude(is_grant), starts_on, ends_on),
        activities=activities,
        later_adjustments_cents=later_adjustments(current, starts_on, ends_on),
    )


def _safe(text: str) -> str:
    # Un text que comença com una fórmula no s'ha d'executar en obrir el CSV.
    return f"'{text}" if text[:1] in ("=", "+", "-", "@") else text


def to_csv(report: DepartmentReport) -> str:
    """El CSV de l'informe (S-M09-10), en cèntims enters perquè no hi hagi arrodoniments."""
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";", lineterminator="\n")
    writer.writerow([_("Departament"), _("Concepte"), _("Import (cèntims)")])
    for name, cents in report.activity_margins_cents.items():
        label = _("Marge: %(name)s") % {"name": name}
        writer.writerow([_safe(report.department), _safe(label), cents])
    rows = [
        (_("Suma dels marges"), report.margins_total_cents),
        (_("Ajustos posteriors"), report.later_adjustments_cents),
        (_("Despeses sense activitat"), -report.expenses_without_activity_cents),
        (_("Ajuts"), report.grants_cents),
        (_("Altres ingressos sense activitat"), report.other_income_cents),
        (_("Total del departament"), report.total_cents),
    ]
    for label, cents in rows:
        writer.writerow([_safe(report.department), label, cents])
    return out.getvalue()
