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

from django.db.models import Case, Max, Min, OuterRef, Q, Subquery, Sum, When
from django.db.models.functions import Greatest, Least, TruncDate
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
        .select_related(
            "activity__department",
            "activity__outing_type",
            "activity__project",
            "activity__subtype",
        )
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


def _net(rows, entered_on, annulled_on, period) -> int:
    """El que ha entrat dins el període menys el que s'hi ha anul·lat: cada contramoviment compta
    amb la seva data i un període tancat no canvia (RN-T25 i RN-T29)."""
    totals = rows.aggregate(
        plus=Sum("amount_cents", filter=Q(**{f"{entered_on}__range": period})),
        minus=Sum("amount_cents", filter=Q(**{f"{annulled_on}__range": period})),
    )
    return (totals["plus"] or 0) - (totals["minus"] or 0)


def _allocated(expenses):
    """Les parts repartides (T-M09-07), que ja són dins el marge de cada activitat o als ajustos
    posteriors. `entered`, el dia que deixen de ser «sense activitat»: el del repartiment, si és
    posterior al pagament. Una part que ja és dins un marge recalculat hi compta des del tancament
    de l'activitat (RN-M09-24).

    shortcut: corregir un repartiment fet en un període ja tancat canvia aquell informe, perquè
    només se'n desa l'import d'ara (l'activitat encara era oberta, o és d'un període posterior
    reobert). Si mai passa, cal un historial de repartiments."""
    included = (
        MarginSnapshot.objects.filter(activity=OuterRef("activity"))
        .order_by()
        .values("activity")
        .annotate(first=Min("closed_at"), last=Max("closed_at"))
        .filter(last__gte=OuterRef("created_at"))
        .values("first")
    )
    annulled_on = "expense__annulment__reversal_movement__value_date"
    # A PostgreSQL, `Least` no fa cas d'un nul.
    allocated_on = TruncDate(Least("created_at", Subquery(included)))
    return ExpenseAllocation.objects.filter(expense__in=expenses).alias(
        entered=Greatest("expense__paid_movement__value_date", allocated_on),
        annulled=Case(
            When(**{f"{annulled_on}__isnull": False}, then=Greatest("entered", annulled_on))
        ),
    )


def without_activity(department, period) -> tuple[int, int, int]:
    """(Despeses, ajuts, altres ingressos) del departament que no són de cap activitat (S-M09-06).
    Les despeses pagades compten per la data de valor del pagament i les anul·lades es resten el
    dia del contramoviment, com els ingressos: un període tancat no canvia (RN-M09-11 i RN-T29)."""
    paid = Expense.objects.filter(department=department, paid_movement__isnull=False)
    spent = _net(
        paid, "paid_movement__value_date", "annulment__reversal_movement__value_date", period
    )
    # Els que porten l'activitat ja són dins el seu marge (RN-M09-03): aquí, només la resta.
    incomes = OtherIncome.objects.filter(department=department, activity__isnull=True)
    received = ("movement__value_date", "movement__reversal__value_date", period)
    is_grant = Q(kind=OtherIncome.Kind.GRANT)
    return (
        spent - _net(_allocated(paid), "entered", "annulled", period),
        _net(incomes.filter(is_grant), *received),
        _net(incomes.exclude(is_grant), *received),
    )


def department_report(department, starts_on, ends_on, group_by="activity") -> DepartmentReport:
    """`margins.department_report` (M09-8) per a un període (dates incloses)."""
    current = _current_margins(department)
    margins, activities = _frozen_margins(current, starts_on, ends_on, group_by)
    expenses, grants, others = without_activity(department, (starts_on, ends_on))
    return DepartmentReport(
        department=department.name,
        activity_margins_cents=margins,
        expenses_without_activity_cents=expenses,
        grants_cents=grants,
        other_income_cents=others,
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
