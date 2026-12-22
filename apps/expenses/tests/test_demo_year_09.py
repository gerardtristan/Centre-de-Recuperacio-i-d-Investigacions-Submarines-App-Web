"""Despeses, altres ingressos, voluntariat i ajuts del conjunt «any»
(docs/guies/dades-demo-any.md, 13 i 16), amb una sola càrrega per a tot el fitxer."""

import datetime

import pytest
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.activities.models import Activity, OutingType
from apps.activities.tests.test_demo_year import join
from apps.core import demo_year
from apps.core.management.commands.seed_demo_data import YEAR_PLANS
from apps.core.models import Department
from apps.expenses.models import Expense, ExpenseAllocation, OtherIncome, VolunteerHours
from apps.grants.models import GrantApplication, GrantExpenseLink, GrantRequirement

pytestmark = pytest.mark.django_db
TODAY = datetime.date(2026, 12, 22)
PASSWORD = "contrasenya-de-proves-1954"  # noqa: S105 (dada inventada de proves)
SECRET = "PROVESCRISNOESSECRETPROVESCRIS22"  # noqa: S105 gitleaks:allow (TOTP de prova)


@pytest.fixture(scope="module")
def year(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock(), transaction.atomic():
        year = demo_year.Year(password=PASSWORD, totp_secret=SECRET, today=TODAY)
        for plan in YEAR_PLANS:
            plan(year)
        for row in demo_year.table("4"):
            if int(row["Núm."]) > 140:
                year.at(year.day(row["Alta"]), "12:00", join, year, row)
        for row in demo_year.table("10.1"):
            year.at(demo_year.START, "10:00", outing, year, row)
        year.run()
        yield year
        transaction.set_rollback(True)


def outing(year, row):
    """Les sortides arriben en una altra branca: aquí, el mínim per imputar-hi una despesa."""
    day = year.day(row["Dia"])
    activity = Activity.objects.create(
        kind=Activity.Kind.OUTING, outing_type=OutingType.objects.first(), title=row["Títol"],
        starts_on=day, ends_on=day, registration_closes_at=year._moment(day, "08:00"),
        max_places=1, payment_window_hours=48, price_member_cents=0, price_non_member_cents=0,
        department=Department.objects.get(name="Sortides"),
        responsible=year.get("admin", "cursos-demo").person,
    )  # fmt: skip
    year.put("activity", row["Codi"], activity)


def day(moment):
    return timezone.localdate(moment)


def documented():
    return Expense.objects.exclude(invoice_number__startswith="PROVA-FED")


def test_les_50_despeses_tenen_la_data_l_import_i_l_estat_del_document(year):
    rows = demo_year.table("13.2")
    assert documented().count() == len(rows) == 50
    states = {"Pagada": "paid", "Per pagar": "to_pay", "Anul·lada": "annulled"}
    for row in rows:
        expense = year.get("expense", row["Ordre"])
        assert expense.invoice_date == day(expense.recorded_at) == year.day(row["Data"])
        assert expense.amount_cents == demo_year.cents(row["Import"])
        assert expense.status == states[row["Estat"]]
        assert expense.invoice_file_id and expense.invoice_masking_not_needed
        if expense.paid_movement:
            paid_on = expense.invoice_date + datetime.timedelta(days=5)
            assert expense.paid_movement.value_date == paid_on
            assert day(expense.paid_movement.recorded_at) == paid_on
    paid = documented().filter(status="paid").aggregate(total=Sum("amount_cents"))["total"]
    assert paid == 1_242_400


def test_cada_despesa_imputada_ho_es_del_tot(year):
    expected = {row["Imputada a"]: 0 for row in demo_year.table("13.2") if row["Imputada a"]}
    for row in demo_year.table("13.2"):
        if row["Imputada a"]:
            expected[row["Imputada a"]] += demo_year.cents(row["Import"])
    margins = demo_year.table("16.4")
    assert expected == {
        row["Codi"]: demo_year.cents(row["Despeses imputades"])
        for row in margins
        if row["Despeses imputades"] != "0,00 €"
    }
    for code, cents in expected.items():
        rows = ExpenseAllocation.objects.filter(activity=year.get("activity", code))
        assert rows.aggregate(total=Sum("amount_cents"))["total"] == cents, code


def test_els_altres_ingressos_i_les_hores_de_voluntariat(year):
    assert OtherIncome.objects.count() == 6
    assert OtherIncome.objects.aggregate(total=Sum("amount_cents"))["total"] == 827_600
    assert VolunteerHours.objects.aggregate(total=Sum("hours"))["total"] == 160
    assert {day(row.recorded_at) for row in VolunteerHours.objects.all()} == {
        year.day(row["Data"]) for row in demo_year.table("13.5")
    }


def test_els_quatre_ajuts(year):
    found = {code: year.get("grant", code) for code in ("J1", "J2", "J3", "J4")}
    assert {code: row.status for code, row in found.items()} == {
        "J1": "granted", "J2": "preparing", "J3": "denied", "J4": "detected",
    }  # fmt: skip
    j1 = found["J1"]
    links = GrantExpenseLink.objects.filter(application=j1)
    assert links.aggregate(total=Sum("amount_cents"))["total"] == 118_200
    assert j1.amount_granted_cents - 118_200 == 131_800
    assert j1.submitted_on == datetime.date(2026, 2, 20)
    assert GrantRequirement.objects.get().application == j1
    assert [d.ready for d in found["J2"].documents.order_by("pk")] == [True, True, False, False]
    assert found["J2"].call.closes_on == TODAY + datetime.timedelta(days=25)
    assert GrantApplication.objects.count() == 4
