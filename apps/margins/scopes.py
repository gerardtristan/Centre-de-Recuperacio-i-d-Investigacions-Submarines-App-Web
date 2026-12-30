"""Finances per àmbit (ENC-166 a; decisió 134; MG8): ingressos, costos i benefici d'un període,
repartits per departament, tipus d'activitat, subtipus, projecte o activitat.

No fa cap càlcul nou: són els marges congelats, els ajustos posteriors i els imports sense
activitat de l'informe per departament (`reports`), sense sumar-los encara. Per això la suma de
tots els àmbits és, al cèntim, la dels informes dels departaments del mateix període.

Cada import surt en un sol àmbit de cada repartiment: una activitat té un sol departament, un sol
tipus i, com a molt, un subtipus i un projecte (sense, «Sense subtipus» o «Sense projecte»). El que
no és de cap activitat surt a «Ajuts» (RN-M09-08) o a «Sense activitat»."""

from dataclasses import dataclass

from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core.models import Department

from . import reports
from .adjustments import by_activity

DIMENSIONS = ("department", "kind", "subtype", "project", "activity")


@dataclass
class Scope:
    key: str
    name: str
    income_cents: int = 0
    costs_cents: int = 0
    # Amb signe: el que ha entrat per a activitats ja tancades (RN-M09-07).
    adjustments_cents: int = 0

    @property
    def result_cents(self) -> int:
        return self.income_cents - self.costs_cents + self.adjustments_cents


def _scope_of(activity, dimension) -> tuple[str, str]:
    if dimension == "department":
        return str(activity.department_id), activity.department.name
    if dimension == "kind":
        if activity.outing_type_id is None:
            return "curs", _("Cursos")
        return str(activity.outing_type_id), activity.outing_type.name
    own = {"subtype": activity.subtype_id, "project": activity.project_id, "activity": activity.pk}
    return str(own[dimension] or "cap"), reports._label(activity, dimension)


def scopes(dimension, starts_on, ends_on, department=None) -> list[Scope]:
    """Els àmbits que tenen alguna cosa dins el període (dates incloses), de tots els departaments
    o d'un de sol."""
    if dimension not in DIMENSIONS:
        raise ValueError(f"repartiment desconegut: {dimension}")
    found: dict[str, Scope] = {}

    def scope(key, name) -> Scope:
        return found.setdefault(key, Scope(key, name))

    for dept in [department] if department else Department.objects.order_by("name"):
        current = reports._current_margins(dept)
        later = by_activity(current, starts_on, ends_on)
        for snapshot, closed_at in current:
            closed = starts_on <= timezone.localdate(closed_at) <= ends_on
            adjustments = later.get(snapshot.activity_id, 0)
            if not (closed or adjustments):
                continue
            row = scope(*_scope_of(snapshot.activity, dimension))
            row.adjustments_cents += adjustments
            if closed:
                row.income_cents += snapshot.income_enrolments_cents
                row.income_cents += snapshot.other_direct_income_cents
                row.costs_cents += snapshot.direct_costs_cents + snapshot.material_cost_cents
        expenses, grants, others = reports.without_activity(dept, (starts_on, ends_on))
        own = (str(dept.pk), dept.name) if dimension == "department" else None
        if grants:
            scope(*own or ("ajuts", _("Ajuts"))).income_cents += grants
        if expenses or others:
            row = scope(*own or ("sense", _("Sense activitat")))
            row.income_cents += others
            row.costs_cents += expenses
    last = ("cap", "ajuts", "sense")
    # Les activitats ja venen per data; la resta, pel nom.
    return sorted(
        found.values(),
        key=lambda s: (s.key in last, "" if dimension == "activity" else s.name.casefold()),
    )
