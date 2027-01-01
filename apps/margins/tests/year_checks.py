"""Marges i períodes del conjunt «any» (docs/guies/dades-demo-any-diners.md, 13.8, i els resums 16.1
i 16.4 de `dades-demo-any.md`). Les executa `apps/core/tests/test_demo_year_full.py`, amb una sola
càrrega per a totes les apps."""

from collections import Counter

from django.db.models import Sum
from django.utils import timezone

from apps.accounts.models import Account
from apps.activities.models import Activity, Enrolment, EnvironmentalResult
from apps.core import demo_year
from apps.core.models import Person
from apps.equipment.models import EquipmentItem
from apps.expenses.models import Expense, ExpenseAllocation, VolunteerHours
from apps.margins import calc
from apps.margins.models import (
    LowMarginAlert,
    MarginSnapshot,
    NoEnrolmentsAlert,
    Period,
    PeriodEvent,
    PlannedCost,
)
from apps.margins.services import activity_margin
from apps.members.models import Member, MemberRequest


def check_els_recomptes_del_document(year):
    """16.1, amb tot el conjunt carregat alhora."""
    pending = year.get("person", "305")  # la fitxa 157 (6.3)
    states = Counter(Member.objects.exclude(person=pending).values_list("status", flat=True))
    done, courses, future = (
        Activity.objects.filter(
            pk__in=[year.get("activity", row["Codi"]).pk for row in demo_year.table(section)]
        )
        for section in ("10.1", "9", "11")
    )
    held = done.exclude(status=Activity.Status.CANCELLED)
    attended = Enrolment.objects.filter(status=Enrolment.Status.CONFIRMED)
    results = EnvironmentalResult.objects.all()
    guests = [year.get("person", row["Ref."]).pk for row in demo_year.table("7")]
    kilos = sum(row.waste_grams for row in results) / 1000
    found = {
        "Fitxes de soci (sense comptar el pendent Òscar Vilanova)": states.total(),
        "Socis actius / impagats / baixes": (
            f"{states['active']}/{states['unpaid']}/{states['left']}"
        ),
        "No socis de la llista G": Person.objects.filter(pk__in=guests, member=None).count(),
        "Comptes d'administració": Account.objects.filter(kind=Account.Kind.ADMIN).count(),
        "Cursos i especialitats de l'apartat 9": courses.count(),
        "Alumnes d'aquests cursos": attended.filter(activity__in=courses).count(),
        "Altes pendents": MemberRequest.objects.filter(kind="join", status="pending").count(),
        "Activitats fetes de l'apartat 10": held.count(),
        "Activitats cancel·lades": done.count() - held.count(),
        "De les fetes, de medi ambient": held.filter(outing_type__is_environmental=True).count(),
        "Participacions a l'apartat 10, sense les cancel·lades": (
            attended.filter(activity__in=held).count()
        ),
        "Residus recollits": f"{kilos:.2f} kg".replace(".", ","),
        "Espècies diferents": len({n for row in results for n in row.species.splitlines()}),
        "Peces de material": EquipmentItem.objects.count(),
        "Despeses": Expense.objects.exclude(invoice_number__startswith="PROVA-FED").count(),
        "Hores de voluntariat": int(VolunteerHours.objects.aggregate(t=Sum("hours"))["t"]),
        "Activitats futures": future.count(),
    }
    written = {row["Què"]: row["Valor"] for row in demo_year.table("16.1")}
    written.pop("Dels d'administració, els de la taula 2.1")  # ho mira members
    assert {key: str(value) for key, value in found.items()} == written


def margins(year) -> list[dict[str, str]]:
    """Les files de 16.4, tal com surten de la càrrega: cobrat, altres ingressos de l'activitat,
    despeses imputades, cost del material (lloguers i ús) i marge."""

    def euros(cents):
        whole, rest = divmod(abs(cents), 100)
        return f"{'-' if cents < 0 else ''}{whole:,}".replace(",", ".") + f",{rest:02d} €"

    rows = []
    for source in (*demo_year.table("9"), *demo_year.table("10.1")):
        activity = year.get("activity", source["Codi"])
        margin = activity_margin(activity, calc.REAL)
        spent = ExpenseAllocation.objects.filter(activity=activity).aggregate(
            total=Sum("amount_cents")
        )["total"]
        income = margin.income_enrolments_cents + margin.other_direct_income_cents
        if income or spent or margin.margin_cents:
            rows.append({
                "Codi": source["Codi"],
                "Cobrat": euros(margin.income_enrolments_cents),
                "Altres ingressos": euros(margin.other_direct_income_cents),
                "Despeses imputades": euros(spent or 0),
                "Material": euros(income - margin.margin_cents - (spent or 0)),
                "Marge": euros(margin.margin_cents),
            })  # fmt: skip
    return rows


def check_el_marge_real_de_cada_activitat(year):
    """16.4. De la taula només es miren les columnes que té."""
    written = demo_year.table("16.4")
    found = {row["Codi"]: row for row in margins(year)}
    wrong = [
        (row["Codi"], key, value, found.get(row["Codi"], {}).get(key))
        for row in written
        for key, value in row.items()
        if row["Codi"] in found and found[row["Codi"]].get(key) != value
    ]
    assert not wrong, wrong
    assert {row["Codi"] for row in written} == set(found)


def check_les_activitats_acabades_tenen_el_marge_congelat(year):
    halfway = {row["Codi"] for row in demo_year.table("10.7")}
    for source in (*demo_year.table("9"), *demo_year.table("10.1")):
        activity = year.get("activity", source["Codi"])
        if activity.status in ("closed", "done"):
            frozen = MarginSnapshot.objects.filter(activity=activity).exists()
            assert frozen == (source["Codi"] not in halfway), source["Codi"]


def check_els_exercicis_de_2024_i_2025_son_tancats(year):
    closed = Period.objects.filter(status="closed").order_by("starts_on")
    assert closed.first().starts_on == demo_year.START
    assert f"{closed.last().ends_on:%d/%m/%Y}" == "31/12/2025"
    opened = Period.objects.filter(status="open")
    assert opened.last().starts_on == year.today.replace(day=1)
    assert opened.count() == (year.today.year - 2026) * 12 + year.today.month
    events = PeriodEvent.objects.filter(action=PeriodEvent.Action.CLOSE)
    assert {f"{timezone.localdate(event.at):%d/%m/%Y}" for event in events} == {
        row["Data"] for row in demo_year.table("13.8") if row["Fet"] == "Tancar"
    }
    assert [event.exceptions[0]["reason"] for event in events if event.exceptions] == [
        "El taller n'enviarà un duplicat", "El taller n'enviarà un duplicat",
    ]  # fmt: skip
    assert PeriodEvent.objects.filter(action=PeriodEvent.Action.REOPEN).count() == 1
    assert MarginSnapshot.objects.filter(supersedes__isnull=False).count() == 1


def check_els_costos_previstos_i_l_avis_de_marge_baix(year):
    for row in demo_year.tables("13.8")[1]:
        cost = PlannedCost.objects.get(
            activity=year.get("activity", row["Activitat"]), category__name=row["Categoria"]
        )
        assert cost.amount_cents == demo_year.cents(row["Import"])
    low = set(LowMarginAlert.objects.values_list("activity", flat=True))
    assert {year.get("activity", code).pk for code in ("F20", "F24")} <= low
    alert = NoEnrolmentsAlert.objects.get()  # ENC-182
    assert alert.activity == year.get("activity", "F26")
