"""ENC-166 (a): «Finances per àmbit» (MG8). La suma dels àmbits encesos és, al cèntim, la dels
informes dels departaments del mateix període, i cap import no hi surt dues vegades. Només dades
inventades."""

import datetime
from types import SimpleNamespace

import pytest

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity
from apps.activities.tests.helpers import a_course, a_project, an_outing, cleaning, outing_type
from apps.activities.tests.test_attendance import opened
from apps.core.models import Department, PrivateFile, Role
from apps.core.money import euros
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses import allocation, income
from apps.margins import closing, reports, scopes
from apps.margins.tests.test_closing import SYSTEM, manager  # noqa: F401 (fixture)
from apps.margins.tests.test_direct_income_enc088 import sponsor
from apps.margins.tests.test_period_closing import DEC, NOV, period, treasurer  # noqa: F401
from apps.margins.tests.test_recompute_enc089 import paid_without_fee
from apps.margins.tests.test_report_adjustments_enc094 import close, on, spend
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount

pytestmark = pytest.mark.django_db
R = Role.Code
URL = "/gestio/marges/finances/"
BOTH = (NOV[0], DEC[1])
DONE = Activity.Status.DONE


def build_world(manager, treasurer):  # noqa: F811
    """Dos departaments, tres sortides i un curs tancats el novembre (període tancat), i el que hi
    entra al desembre: comissió, devolució, patrocini i una factura."""
    minka, other_project = a_project(), a_project()
    school = Department.objects.create(name="Escola inventada")
    environment = {"outing_type": outing_type("Sortida de medi ambient"), "subtype": cleaning()}
    first = opened(an_outing(manager, title="Minka u", project=minka, **environment), DONE)
    second = opened(an_outing(manager, title="Minka dos", project=minka, **environment), DONE)
    dive = opened(an_outing(manager, title="Busseig", project=None), DONE)
    course = opened(a_course(manager, title="Curs inventat"), DONE)
    Activity.objects.filter(pk=course.pk).update(department=school)
    november, _december = period(NOV), period(DEC)
    with on(11, 14):
        paid = {a: paid_without_fee(a) for a in (first, second, dive, course)}
        treasury.record_fee(paid[dive], 30, by=SYSTEM)
        spend(treasurer, 2500, datetime.date(2026, 11, 14), first)
        # Una despesa de 9.000, amb 4.000 a dues activitats i 5.000 sense activitat.
        shared = spend(treasurer, 9000, datetime.date(2026, 11, 14))
        allocation.allocate(
            shared, None, "manual", by=treasurer, amounts={second: 3000, dive: 1000}
        )
        sponsor(treasurer, dive, 1000, value_date=datetime.date(2026, 11, 14))
        sponsor(treasurer, None, 700, value_date=datetime.date(2026, 11, 15), department=school)
        income.record_other_income(
            kind="grant", payer="Diputació Inventada", amount_cents=300000, department=school,
            account=TreasuryAccount.objects.get(name="Banc principal"), by=treasurer,
            value_date=datetime.date(2026, 11, 15), document_file=PrivateFile.objects.get(),
        )  # fmt: skip
    with on(11, 20):
        for activity in paid:
            closing.close_activity(Activity.objects.get(pk=activity.pk), by=treasurer)
    with on(12, 1):
        close(november, treasurer)
    with on(12, 5):
        treasury.record_fee(paid[first], 45, by=SYSTEM)
        treasury.record_refund(paid[course], 2000, reason="Devolució inventada.", by=SYSTEM)
        sponsor(treasurer, second, 500, value_date=datetime.date(2026, 12, 5))
        spend(treasurer, 700, datetime.date(2026, 12, 5), dive)
        spend(treasurer, 333, datetime.date(2026, 12, 6))
    return SimpleNamespace(
        minka=minka, other=other_project, school=school, first=first, dive=dive, course=course
    )


@pytest.fixture
def world(manager, treasurer):  # noqa: F811
    return build_world(manager, treasurer)


def by_name(dimension, days, **kwargs):
    return {
        s.name: (s.income_cents, s.costs_cents, s.adjustments_cents)
        for s in scopes.scopes(dimension, *days, **kwargs)
    }


@pytest.mark.parametrize("dimension", scopes.DIMENSIONS)
@pytest.mark.parametrize("days", [NOV, DEC, BOTH])
def test_criterion_1_the_scopes_add_up_to_the_department_reports(world, dimension, days):
    for department in Department.objects.all():
        report = reports.department_report(department, *days)
        found = scopes.scopes(dimension, *days, department)
        assert sum(s.result_cents for s in found) == report.total_cents
        assert sum(s.adjustments_cents for s in found) == report.later_adjustments_cents
    everything = sum(
        reports.department_report(d, *days).total_cents for d in Department.objects.all()
    )
    found = scopes.scopes(dimension, *days)
    assert everything and sum(s.result_cents for s in found) == everything
    assert len({s.key for s in found}) == len(found)


def test_criterion_2_each_amount_is_in_one_scope_only(world):
    fees = 30 + 45  # la del novembre i la del desembre
    assert by_name("project", NOV) == {
        world.minka.name: (12000, 5500, 0),
        "Ajuts": (300000, 0, 0),
        "Sense activitat": (700, 5000, 0),
        "Sense projecte": (6000 + 1000 + 6000, 1000 + 30, 0),
    }
    assert by_name("project", DEC) == {
        world.minka.name: (0, 0, 500 - 45),
        "Sense activitat": (0, 333, 0),
        "Sense projecte": (0, 0, -2000 - 700),
    }
    assert by_name("kind", BOTH) == {
        "Cursos": (6000, 0, -2000),
        "Sortida de busseig": (7000, 1030, -700),
        "Sortida de medi ambient": (12000, 5500, 455),
        "Ajuts": (300000, 0, 0),
        "Sense activitat": (700, 5333, 0),
    }
    assert by_name("subtype", NOV)["Neteja"] == (12000, 5500, 0)
    assert by_name("department", NOV) == {
        "Escola inventada": (6000 + 300000 + 700, 0, 0),
        "General": (12000 + 7000, 5500 + 1030 + 5000, 0),
    }
    # Un curs concret, al departament i al tipus; el cas d'un sol departament.
    course = f"Curs inventat ({world.course.starts_on:%d/%m/%Y}, núm. {world.course.pk})"
    assert by_name("activity", BOTH, department=world.school)[course] == (6000, 0, -2000)
    spent = sum(costs - adjusted for _in, costs, adjusted in by_name("activity", BOTH).values())
    assert spent == 2500 + 9000 + 333 + 700 + fees + 2000 - 500  # cada una, una vegada


def test_an_unknown_dimension_is_an_error():
    with pytest.raises(ValueError):
        scopes.scopes("persona", *NOV)


# --- La pantalla ----------------------------------------------------------------------------------


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    return lambda role: login_as(make_admin(role), AREA_ADMIN)


def query(**extra):
    return {"departament": "", "des_de": NOV[0].isoformat(), "fins_a": NOV[1].isoformat(),
            "agrupacio": "project", **extra}  # fmt: skip


def test_the_total_is_the_sum_of_the_scopes_that_are_on(world, as_role):
    client = as_role(R.TREASURER)
    response = client.get(URL, query())
    assert [row["on"] for row in response.context["rows"]] == [True] * 4
    assert response.context["total"]["result"] == euros(12000 - 5500 + 300000 - 4300 + 11970)
    key = str(world.minka.pk)
    response = client.get(URL, query(tria="1", ambit=[key, "no-hi-es"]))
    html = main_of(response.content.decode())
    assert [row["on"] for row in response.context["rows"]] == [True, False, False, False]
    assert response.context["total"]["result"] == euros(6500)
    assert "Àmbits sumats: 1 de 4." in html
    only = next(r["only"] for r in response.context["rows"] if r["key"] == key)
    assert client.get(URL + only).context["total"]["result"] == euros(6500)
    everything = response.context["everything"]
    assert client.get(URL + everything).context["on_count"] == 4
    # Cap d'encès: zero, i no pas tots.
    assert client.get(URL, query(tria="1")).context["total"]["income"] == euros(0)


def test_criterion_3_the_ring_has_the_equivalent_table(world, as_role):
    response = as_role(R.TREASURER).get(URL, query())
    html = main_of(response.content.decode())
    assert "gastos-anell" in html
    assert dict(response.context["ring"]) == {
        world.minka.name: 5500, "Ajuts": 0, "Sense activitat": 5000, "Sense projecte": 1030,
    }  # fmt: skip
    table = html[html.index("<table") : html.index("</table>")]
    assert all(euros(cents) in table for cents in (5500, 5000, 1030, 11530))
    assert "style=" not in html


def test_mg8_only_and_read_only(world, as_role):
    assert as_role(R.BOARD).get(URL, query()).status_code == 200
    assert as_role(R.TREASURER).post(URL, query()).status_code == 405
    for role in (R.PRESIDENT, R.SECRETARY, R.COURSES_MANAGER):
        assert as_role(role).get(URL, query()).status_code == 404


def test_a_wrong_period_shows_no_amount(world, as_role):
    client = as_role(R.TREASURER)
    for wrong in (query(des_de="2027-01-01"), query(agrupacio="persona"), {}):
        response = client.get(URL, wrong)
        assert response.status_code == 200 and "rows" not in response.context
